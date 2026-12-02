"""Catalog, timeline, achievements and device endpoints."""
import time
from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, StrictBool

from card_images import ImageQueueBusy, image_id
from catalog_search import CatalogQuery, CatalogSearch, SearchScope
from game_data import ARCHIVE_ERRORS, PNG_SIGNATURE
from inventory import project_inventory
from local_access import COOKIE
from program_logs import log_event
from steam_achievements import read_achievements


PAIR_PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Millennium Companion</title>
<p id="status" role="status">Conectando ao Millennium Companion…</p>
<script>
const secret = location.hash.slice(1);
history.replaceState(null, "", "/pair");
fetch("/pair", {method: "POST", headers: {"Content-Type": "application/json"},
  body: JSON.stringify({secret})}).then(response => {
    if (response.ok) location.replace("/");
    else throw Error();
  }).catch(() => {
    document.getElementById("status").textContent =
      "Link inválido ou expirado. Copie o endereço atual no computador.";
  });
</script></html>"""


class PairRequest(BaseModel):
    secret: str


class DeviceToggle(BaseModel):
    enabled: StrictBool


def register_companion_routes(app, monitor, catalog, access):
    search = CatalogSearch(catalog)
    archive = getattr(catalog, 'archive', None)
    portraits = getattr(catalog, 'character_portraits', {}) if archive else {}
    archetypes = {}
    for card in search.cards:
        for name in card.get('archetypes', []):
            archetypes.setdefault(name, set()).add(card['id'])

    def ownership():
        return project_inventory(monitor.data(), catalog)['owned']

    def recent(store):
        cutoff = time.time() - 86400
        return {int(change['id']) for event in store.events(500)
                if datetime.fromisoformat(event['detected_at']).timestamp() >= cutoff
                for change in event['payload'].get('card_changes', []) if change.get('delta', 0) > 0}

    def inventory_and_recent():
        with monitor.lock:
            snapshot = monitor.data()
            store = monitor.store
        return snapshot, project_inventory(snapshot, catalog), recent(store)

    @app.middleware('http')
    async def protect(request: Request, call_next):
        location = access.host_type(request)
        if not location or not access.same_origin(request):
            return JSONResponse({'detail': 'Acesso restrito ao aplicativo local.'}, status_code=403)
        request.state.is_local = location == 'local'
        if location == 'lan' and request.url.path != '/pair':
            if not access.valid_secret(request.cookies.get(COOKIE, '')):
                return JSONResponse({'detail': 'Abra o link de conexão exibido no computador.'}, status_code=401)
            access.seen(request)
        response = await call_next(request)
        response.headers.setdefault('Cache-Control', 'no-store')
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        return response

    @app.get('/pair', include_in_schema=False)
    def pairing_page():
        return HTMLResponse(PAIR_PAGE)

    @app.post('/pair', include_in_schema=False)
    def pair(request: Request, body: PairRequest):
        if request.state.is_local or not access.valid_secret(body.secret):
            raise HTTPException(status_code=403, detail='Link inválido ou expirado.')
        access.seen(request)
        response = Response(status_code=204)
        response.set_cookie(COOKIE, body.secret, httponly=True, samesite='strict')
        return response

    @app.get('/api/devices')
    def devices(request: Request):
        return access.state(request.state.is_local)

    @app.post('/api/devices/toggle')
    def toggle_devices(request: Request, body: DeviceToggle):
        if not request.state.is_local:
            raise HTTPException(status_code=403, detail='Altere pelo computador.')
        try:
            if body.enabled:
                access.enable(app)
            else:
                access.disable()
        except OSError as error:
            log_event("warning", "devices", "pairing_toggle_failed", "Falha ao atualizar o pareamento.",
                      error_type=type(error).__name__)
            raise HTTPException(status_code=503, detail='Não foi possível abrir a rede local neste endereço e porta.')
        log_event("info", "devices", "pairing_toggled", "Disponibilidade do pareamento atualizada.",
                  state="enabled" if body.enabled else "disabled")
        return access.state()

    @app.get('/api/timeline')
    def timeline(limit: int = Query(120, ge=1, le=500)):
        return {'items': monitor.store.timeline(limit)}

    @app.get('/api/campaign/details')
    def campaign_details():
        def duel_details(index, details):
            opponent = details.get('opponent_id')
            portrait = f'/api/campaign/portraits/{opponent}' if opponent in portraits else None
            return {'index': index, **details, 'opponent_portrait': portrait}

        return {'series': [
            {'index': series, 'duels': [duel_details(index, details) for index, details in sorted(duels.items())]}
            for series, duels in sorted(getattr(catalog, 'campaign', {}).items())
        ]}

    @app.get('/api/campaign/portraits/{character_id}')
    def campaign_portrait(character_id: int):
        try:
            source = portraits.get(character_id)
            image = archive.read_bytes(*source) if source else None
        except ARCHIVE_ERRORS:
            image = None
        if not image or not image.startswith(PNG_SIGNATURE):
            raise HTTPException(404, 'Retrato indisponível.')
        return Response(image, media_type='image/png', headers={'Cache-Control': 'private, max-age=3600'})

    @app.get('/api/catalog')
    def list_catalog(q: str = Query('', max_length=120),
                     ownership: Literal['all', 'owned', 'missing'] = 'all',
                     type: str = '', pack: int | None = None,
                     page: int = Query(1, ge=1), limit: int = Query(40, ge=1, le=100)):
        _, inventory, new = inventory_and_recent()
        query = CatalogQuery.model_construct(q=q, scope=SearchScope.model_construct(pack=pack), page=page, limit=limit)
        return search.find(query, inventory, new, legacy_type=type, legacy_ownership=ownership)

    @app.get('/api/catalog/facets')
    def catalog_facets():
        return search.metadata()

    @app.post('/api/catalog/search')
    def search_catalog(body: CatalogQuery):
        _, inventory, new = inventory_and_recent()
        try:
            return search.find(body, inventory, new)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get('/api/cards/{card_id}')
    def card_detail(card_id: int):
        card = catalog.cards.get(card_id)
        if not card:
            raise HTTPException(status_code=404, detail='Carta indisponível.')
        snapshot, inventory, new = inventory_and_recent()
        owned = inventory['owned']
        decks = snapshot.get('decks', []) + app.state.records.all()['decks']
        packs = {pack['id']: pack['name'] for pack in catalog.packs}
        return card | search.summary(card, owned, new) | {
            'inventory_status': inventory['inventory_status'],
            'related_cards': [search.summary(catalog.cards[item], owned, new)
                              for item in card['related'] if item in catalog.cards][:200],
            'pack_names': [{'id': pack, 'name': packs[pack]} for pack in card['packs'] if pack in packs],
            'deck_names': [deck['name'] for deck in decks if any(
                card_id in deck[section] for section in ('main', 'extra', 'side')
            )],
        }

    @app.get('/api/cards')
    def batch_cards(ids: str = Query('', max_length=600)):
        card_ids = dict.fromkeys(int(value) for value in ids.split(',') if value.isascii() and value.isdecimal())
        _, inventory, new = inventory_and_recent()
        return {'items': [search.summary(catalog.cards[card_id], inventory['owned'], new)
                          for card_id in card_ids if card_id in catalog.cards][:100],
                'inventory_status': inventory['inventory_status']}

    @app.get('/api/cards/{card_id}/image')
    async def card_image(card_id: int, size: Literal['full', 'small'] = 'full'):
        card = catalog.cards.get(card_id)
        code = image_id(card_id, card.get('passcode')) if card else None
        try:
            image = await app.state.card_images.get(code, size) if code is not None else None
        except ImageQueueBusy:
            raise HTTPException(status_code=503, detail='Imagens temporariamente indisponíveis.',
                                headers={'Retry-After': '10', 'Cache-Control': 'no-store'}) from None
        if not image:
            raise HTTPException(status_code=404, detail='Imagem da carta indisponível.')
        return Response(image, media_type='image/jpeg', headers={'Cache-Control': 'private, max-age=604800'})

    @app.get('/api/packs')
    def packs(targets: str = Query('', max_length=1000)):
        target_ids = {int(value) for value in targets.split(',') if value.isascii() and value.isdecimal() and len(value) <= 5}
        owned = {int(key) for key in ownership()}
        items = []
        for pack in catalog.packs:
            ids = set(pack['cards'])
            items.append({key: value for key, value in pack.items()
                          if key not in {'cards', 'rare', 'common_pool', 'rare_pool'}} | {
                'owned': len(ids & owned), 'total': len(ids),
                'missing_targets': len((ids & target_ids) - owned),
            })
        items.sort(key=lambda pack: (-pack['missing_targets'], pack['owned'] / max(1, pack['total']), pack['id']))
        return {'items': items, 'purchase_supported': False}

    @app.get('/api/archetypes')
    def archetype_progress():
        owned = {int(key) for key in ownership()}
        return {'items': [{'name': name, 'owned': len(ids & owned), 'total': len(ids)}
                          for name, ids in sorted(archetypes.items())]}

    @app.get('/api/achievements')
    def achievements(language: Literal['pt', 'en'] = 'pt'):
        return read_achievements(monitor.save, language)
