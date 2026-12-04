"""Millennium Companion server and SQLite monitor."""
import argparse
import asyncio
import hashlib
import json
import logging
import os
import sqlite3
import sys
import threading
import time
import webbrowser
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from activity import ActivityCategory, ActivityEvidence, activity_page
from booster_fifo import register_booster_fifo
from booster_opening import OpeningError, companion_receipt_for_digest, register_booster_routes
from campaign_art import register_campaign_art
from card_images import CardImageCache
from inventory import project_inventory, recent_card_activity
from pack_routes import register_pack_routes
from companion_routes import register_companion_routes
from deck_ai import register_deck_ai
from deck_ai_provider_routes import register_deck_ai_provider_routes
from deck_ai_providers import DeckAIProviders
from decks import register_deck_routes
from diagnostics_routes import register_diagnostics
from duel_tracker import register_duel_tracker
from game_duel import GameDuelReader
from duelist_gallery import gallery_detail, gallery_for_profile, last_defeated
from game_data import Catalog
from game_session import active_steam_save
from local_access import COOKIE, LocalAccess
from program_logs import PROGRAM_LOGGER_NAME, ProgramLogs, log_event
from save_reader import discover_saves, parse_save, read_stable, now, verify_save
from save_source import Source, SourcePreferences, load_startup_catalog, register_save_source
from save_slots import SaveWriteConflict

BASE=Path(__file__).resolve().parent
INTERVAL=.25
LIVE_BOOSTER_INTERVAL = 3
DEFAULT_PORT=8768
APP_VERSION = '0.7.45'
APP_DISPLAY_VERSION = 'v9.11.12'
LOGGER = logging.getLogger(__name__)


@contextmanager
def capture_program_logs(logs):
    if logs is None:
        yield
        return
    program = logging.getLogger(PROGRAM_LOGGER_NAME)
    root = logging.getLogger()
    previous_level, previous_propagation = program.level, program.propagate
    program.setLevel(logging.DEBUG)
    program.propagate = False
    program.addHandler(logs.handler)
    root.addHandler(logs.handler)
    try:
        yield
    finally:
        root.removeHandler(logs.handler)
        program.removeHandler(logs.handler)
        program.setLevel(previous_level)
        program.propagate = previous_propagation


class ReleaseAssets(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code in {200, 206, 304}:
            response.headers['Cache-Control'] = (
                'private, max-age=31536000, immutable' if getattr(sys, 'frozen', False) else 'private, no-cache'
            )
        return response

def dumps(value): return json.dumps(value,ensure_ascii=False,separators=(',',':'))

def default_db():
    if getattr(sys, 'frozen', False):
        return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MillenniumCompanion' / 'history.sqlite3'
    return BASE/'data'/'history.sqlite3'

def saved_at(ns): return datetime.fromtimestamp(ns/1e9,timezone.utc).isoformat()


def preferred_save(saves):
    return next((save for save in saves if active_steam_save(save)), saves[0])

def change_set(old,new):
    a,b=old['collection']['owned'],new['collection']['owned']
    cards=[{'id':int(k),'before':a.get(k,0),'after':b.get(k,0),'delta':b.get(k,0)-a.get(k,0)} for k in sorted(a.keys()|b.keys(),key=int) if a.get(k,0)!=b.get(k,0)]
    stats={k:{'before':v,'after':new['stats'][k],'delta':new['stats'][k]-v} for k,v in old['stats'].items() if new['stats'].get(k)!=v}
    modes={k:{field:new['duels']['modes'][k][field]-v[field] for field in ('played','wins','non_wins')} for k,v in old['duels']['modes'].items() if v!=new['duels']['modes'][k]}
    total={field:new['duels']['total'][field]-old['duels']['total'][field] for field in ('played','wins','non_wins')}
    campaigns=[]
    for x,y in zip(old['campaign'],new['campaign']):
        for i,j in zip(x['duels'],y['duels']):
            if i!=j: campaigns.append({'series':y['series'],'index':j['index'],'before':i,'after':j})
    dp=new['dp']-old['dp']; added=sum(max(0,x['delta']) for x in cards)
    other={k:{'before':old[k],'after':new[k]} for k in ('unlocks','decks','battle_packs','last_played','play_count') if old.get(k)!=new.get(k)}
    tags=[]
    if total['played']>0: tags.append('duel')
    if total['wins']>0: tags.append('victory')
    if total['non_wins']>0: tags.append('non_win')
    if added and dp<0 and not total['played'] and not any(x['delta']<0 for x in cards): tags.append('possible_pack')
    if cards: tags.append('collection')
    if dp: tags.append('dp')
    if campaigns: tags.append('campaign')
    if stats: tags.append('stats')
    tags.extend(other.keys())
    if not tags: tags=['save_only']
    return {'tags':tags,'dp_delta':dp,'cards_added':added,'copies_delta':new['collection']['copies']-old['collection']['copies'],
            'distinct_delta':new['collection']['distinct']-old['collection']['distinct'],'card_changes':cards,'stat_changes':stats,
            'duel_delta':total,'mode_deltas':modes,'campaign_changes':campaigns,'other_changes':other}

class Store:
    def __init__(self,path,profile):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.profile=profile
        with self.connect() as db:
            db.executescript('''PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, profile TEXT NOT NULL, detected_at TEXT NOT NULL, saved_at TEXT NOT NULL, mtime INTEGER NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS snapshots_profile ON snapshots(profile,id);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, profile TEXT NOT NULL, snapshot_id INTEGER, detected_at TEXT NOT NULL, saved_at TEXT NOT NULL, origin TEXT NOT NULL, unique_key TEXT, payload TEXT NOT NULL, UNIQUE(profile,unique_key));
            CREATE INDEX IF NOT EXISTS events_profile ON events(profile,id);
            CREATE INDEX IF NOT EXISTS events_profile_detected_at ON events(profile, julianday(detected_at));''')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        try:
            with db:yield db
        finally:db.close()
    def latest(self):
        with self.connect() as db:
            row=db.execute('SELECT * FROM snapshots WHERE profile=? ORDER BY id DESC LIMIT 1',(self.profile,)).fetchone()
            return dict(row)|{'payload':json.loads(row['payload'])} if row else None
    def record(self,parsed,mtime,digest,raw=None):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM snapshots WHERE profile=? ORDER BY id DESC LIMIT 1',(self.profile,)).fetchone()
            if row and row['digest']==digest and row['mtime']==mtime:return row['id'],False
            t=now();st=saved_at(mtime)
            cur=db.execute('INSERT INTO snapshots(profile, detected_at,saved_at,mtime,digest,payload) VALUES(?,?,?,?,?,?)',(self.profile,t,st,mtime,digest,dumps(parsed)))
            i=cur.lastrowid
            opening = companion_receipt_for_digest(db, digest, self.profile, raw)
            if row or opening:
                change = change_set(json.loads(row['payload']) if row else parsed, parsed)
                origin, key = 'monitor', None
                if opening:
                    key = 'booster:' + opening['receipt_id']
                    already_recorded = db.execute(
                        'SELECT 1 FROM events WHERE profile=? AND unique_key=?', (self.profile, key)
                    ).fetchone()
                    if already_recorded:
                        return i, True
                    change['tags'] = [tag for tag in change['tags'] if tag != 'possible_pack']
                    change['booster_opening'] = opening
                    origin = 'companion'
                db.execute('INSERT INTO events(profile,snapshot_id,detected_at,saved_at,origin,unique_key,payload) VALUES(?,?,?,?,?,?,?)',
                           (self.profile, i, t, st, origin, key, dumps(change)))
            return i,True
    def import_legacy(self,path):
        if not path or not path.exists():return
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        with self.connect() as db:
            for e in reversed(data.get('events',[])):
                tags=['collection'] if e.get('changes') else ['save_only']
                if e.get('dp_delta'):tags.append('dp')
                if e.get('added',0) and e.get('dp_delta',0)<0:tags.append('possible_pack')
                payload={'tags':tags,'dp_delta':e.get('dp_delta',0),'cards_added':e.get('added',0),'copies_delta':e.get('copies_delta',0),'distinct_delta':e.get('distinct_delta',0),'card_changes':e.get('changes',[]),'stat_changes':{},'duel_delta':None,'mode_deltas':{},'campaign_changes':[],'other_changes':{}}
                key='legacy:'+hashlib.sha256(dumps(e).encode()).hexdigest()
                db.execute('INSERT OR IGNORE INTO events(profile,detected_at,saved_at,origin,unique_key,payload) VALUES(?,?,?,?,?,?)',(self.profile,e['detected_at'],e['saved_at'],'prototype-v1',key,dumps(payload)))
    def events(self,limit=100,before=None):
        query='SELECT id,snapshot_id,detected_at,saved_at,origin,payload FROM events WHERE profile=?'
        args=[self.profile]
        if before is not None:query+=' AND id<?';args.append(before)
        query+=' ORDER BY id DESC LIMIT ?';args.append(limit)
        with self.connect() as db:
            return [dict(r)|{'payload':json.loads(r['payload'])} for r in db.execute(query,args)]
    def victory_events(self):
        with self.connect() as db:
            for row in db.execute('''SELECT saved_at, payload FROM events WHERE profile=?
                AND json_extract(payload, '$.duel_delta.wins') > 0
                AND (json_array_length(payload, '$.campaign_changes') > 0
                    OR json_extract(payload, '$.other_changes.unlocks.after.challenge_states') IS NOT NULL)
                ORDER BY id DESC''', (self.profile,)):
                yield {'saved_at': row['saved_at'], 'payload': json.loads(row['payload'])}
    def recent_card_gains(self, since):
        with self.connect() as db:
            return db.execute("""
                SELECT CAST(json_extract(change.value, '$.id') AS INTEGER) AS card_id,
                       MAX(CASE WHEN json_extract(change.value, '$.before') = 0
                           THEN CAST(strftime('%s', event.detected_at) AS INTEGER) END) AS first_copy_at
                FROM events AS event, json_each(event.payload, '$.card_changes') AS change
                WHERE event.profile=? AND julianday(event.detected_at) >= julianday(?,'unixepoch')
                      AND json_extract(change.value, '$.delta') > 0
                GROUP BY card_id
            """, (self.profile, since)).fetchall()
    def count(self):
        with self.connect() as db:return db.execute('SELECT COUNT(*) FROM events WHERE profile=?',(self.profile,)).fetchone()[0]

    def timeline(self, limit):
        with self.connect() as db:
            rows = db.execute("""
                SELECT saved_at, json_extract(payload, '$.dp') AS dp,
                       json_extract(payload, '$.duels.total.wins') AS wins,
                       json_extract(payload, '$.duels.total.non_wins') AS non_wins
                FROM snapshots WHERE profile=? ORDER BY id DESC LIMIT ?
            """, (self.profile, limit)).fetchall()
            return [dict(row) for row in reversed(rows)]

class Monitor:
    def __init__(self,save,db,legacy=None,auto_discover=False):
        self.save=save.resolve();self.store=Store(db,hashlib.sha256(str(self.save).casefold().encode()).hexdigest())
        self.store.import_legacy(legacy);self.lock=threading.RLock();self.last=self.store.latest();self.revision=0
        self.status='waiting';self.message='Aguardando save';self.checked_at=None;self.stop=threading.Event()
        self.auto_discover = auto_discover
        self.last_discovery = float('-inf')
        self.tick_lock = threading.Lock()
        self.observe_booster = None
        self.live_booster = None
        self.next_booster_check = 0
    def request_booster_check(self):
        with self.lock:
            self.next_booster_check = 0
    def select_save(self, save, persist):
        with self.tick_lock, self.lock:
            if save != self.save or self.auto_discover:
                profile = hashlib.sha256(str(save).casefold().encode()).hexdigest()
                store = Store(self.store.path, profile)
                latest = store.latest()
                persist()
                self.save, self.store, self.last = save, store, latest
                self.auto_discover = False
                self.live_booster = None
                self.next_booster_check = 0
                self.status = 'waiting'
                self.message = 'Aguardando save'
                self.checked_at = None
                self.revision += 1
            else:
                persist()
        self.tick()
    def tick(self, *, refresh_live=False):
        if refresh_live:
            self.request_booster_check()
        with self.tick_lock:
            self.read_snapshot()
    def read_snapshot(self):
        try:
            if self.auto_discover and time.monotonic() - self.last_discovery >= 3:
                self.last_discovery = time.monotonic()
                saves = discover_saves()
                if saves:
                    save = preferred_save(saves)
                    profile = hashlib.sha256(str(save).casefold().encode()).hexdigest()
                    store = Store(self.store.path, profile)
                    latest = store.latest()
                    with self.lock:
                        self.save, self.store, self.last = save, store, latest
                        self.auto_discover = False
                        self.live_booster = None
                        self.next_booster_check = 0
                        self.revision += 1
                    log_event("info", "save", "save_discovered", "Save detectado automaticamente.")
            with self.lock:
                current, store, save = self.last, self.store, self.save
            data, mtime, digest = read_stable(save)
            digest_changed = not current or current['digest'] != digest
            latest = current
            if digest_changed or current['mtime'] != mtime:
                store.record(parse_save(data), mtime, digest, data)
                latest = store.latest()
            else:
                verify_save(data)

            check_at = time.monotonic()
            with self.lock:
                observer = self.observe_booster
                live = self.live_booster
                if observer is not None and (digest_changed or check_at >= self.next_booster_check):
                    self.next_booster_check = check_at + LIVE_BOOSTER_INTERVAL
                else:
                    observer = None
            if observer is not None:
                # Native verification and SQLite reads must not hold the state lock.
                try:
                    live = observer(store, save, data, digest)
                except (OSError, ValueError, sqlite3.Error):
                    live = None
            with self.lock:
                connected = self.status != 'connected'
                source_changed = (live is None) != (self.live_booster is None)
                if latest is not current or live != self.live_booster or self.status != 'connected':
                    self.revision += 1
                self.last, self.live_booster = latest, live
                self.status='connected';self.message='Save conectado';self.checked_at=now()
            if connected:
                log_event("info", "save", "save_connected", "Monitoramento do save conectado.")
            if digest_changed:
                log_event("debug", "save", "snapshot_read", "Nova versão do save lida.")
            if source_changed:
                log_event("debug", "save", "save_source_changed", "Fonte dos dados do jogo atualizada.",
                          source="session" if live is not None else "save")
        except (OSError,ValueError) as exc:
            message=str(exc) if isinstance(exc,ValueError) else 'Save indisponível. Aguardando nova leitura.'
            with self.lock:
                changed = self.status != 'waiting' or message != self.message or self.live_booster is not None
                if changed:
                    self.revision += 1
                self.live_booster = None
                self.next_booster_check = 0
                self.status='waiting';self.message=message;self.checked_at=now()
            if changed:
                log_event("warning", "save", "save_waiting", "Aguardando nova leitura do save.",
                          error_type=type(exc).__name__)
        except Exception as exc:
            failed = f'Falha de monitoramento: {type(exc).__name__}'
            with self.lock:
                changed = self.status != 'error' or self.message != failed
                self.live_booster = None
                self.next_booster_check = 0
                self.status='error';self.message=failed;self.checked_at=now()
                if changed:
                    self.revision += 1
            if changed:
                log_event("error", "save", "monitor_failed", "Falha no monitoramento do save.",
                          error_type=type(exc).__name__)
    def run(self):
        while not self.stop.is_set():self.tick();self.stop.wait(INTERVAL)
    def data(self):
        with self.lock:
            if self.live_booster is not None:
                return self.live_booster
            return self.last['payload'] if self.last else {}
    def state(self):
        with self.lock:
            row=self.last
            live = self.live_booster
            return {'status':self.status,'message':self.message,'revision':self.revision,'checked_at':self.checked_at,'interval_ms':int(INTERVAL*1000),
                    'snapshot_id':row['id'] if row else None,'saved_at':row['saved_at'] if row else None,'hash':row['digest'][:12] if row else None,
                    'data_stale':bool(row and self.status != 'connected'),
                    'data_source':'session' if live is not None else 'save',
                    'history_count':self.store.count(),'data':live if live is not None else (row['payload'] if row else None),
                    'events':self.store.events(40)}

def create_app(monitor, catalog=None, port=DEFAULT_PORT, *, save_source=None, desktop=False, catalog_ms=None,
               deck_ai_providers=None):
    catalog = catalog if catalog is not None else Catalog()
    access = LocalAccess(port)
    deck_ai_providers = DeckAIProviders(monitor.store.path.parent) if deck_ai_providers is None else deck_ai_providers
    state_cache = None
    state_revision = None
    try:
        logs = ProgramLogs(monitor.store.path.with_name("program-logs.sqlite3"))
    except (OSError, sqlite3.Error):
        logs = None

    def public_state():
        nonlocal state_cache, state_revision
        with monitor.lock:
            revision = (monitor.store.profile, monitor.revision)
            if state_revision == revision:
                return {**state_cache, "checked_at": monitor.checked_at}
            current = monitor.state()
            store = monitor.store
            records = app.state.records
            raw = current["data"]
            if raw is not None:
                current["data"] = {**raw, "collection": project_inventory(raw, catalog)}
                if "decks" in raw:
                    current["data"]["decks"] = records.game_decks(raw["decks"], store)
            current["profile"] = store.profile
            _, current["new_cards"] = recent_card_activity(store, catalog)
            current["deck_revision"] = records.revision
            current["catalog_discovery"] = app.state.catalog_discovery()
            current["last_defeated"] = last_defeated(
                catalog, raw, store.victory_events(), app.state.duel_tracker.last_gallery_win(store.profile),
            )
            current["activity"] = activity_page(store, limit=5)["items"]
            state_cache, state_revision = current, revision
            return current

    def run_booster_fifo():
        while not monitor.stop.is_set():
            try:
                app.state.booster_fifo.advance()
            except (OpeningError, SaveWriteConflict, OSError, sqlite3.Error):
                LOGGER.debug('Fila de boosters aguardando nova leitura.', exc_info=True)
            monitor.stop.wait(1)

    def run_catalog_discovery():
        while not monitor.stop.is_set():
            try:
                app.state.scan_game_catalog()
            except (OSError, sqlite3.Error, ValueError) as error:
                log_event("warning", "catalog", "catalog_check_failed", "Falha ao verificar o catálogo.",
                          error_type=type(error).__name__)
            monitor.stop.wait(1)

    @asynccontextmanager
    async def lifespan(app):
        with capture_program_logs(logs):
            log_event("info", "app", "session_started", "Serviço local iniciado.",
                      source="desktop" if desktop else "browser")
            pack_count = len(catalog.packs)
            log_event("info" if pack_count else "warning", "catalog", "startup_catalog",
                      "Verificação inicial do catálogo concluída.", pack_count=pack_count,
                      catalog_status=getattr(catalog, "status", "unknown"),
                      starter_status=getattr(catalog, "starter_status", None), duration_ms=catalog_ms)
            app.state.card_images = CardImageCache(monitor.store.path.parent / 'card-images')
            monitor.stop.clear()
            monitor.tick();thread=threading.Thread(target=monitor.run,daemon=True);thread.start()
            booster_thread = threading.Thread(target=run_booster_fifo, name='booster-fifo', daemon=True)
            booster_thread.start()
            catalog_thread = threading.Thread(target=run_catalog_discovery, name='game-catalog-discovery', daemon=True)
            catalog_thread.start()
            try:
                yield
            finally:
                monitor.stop.set()
                booster_thread.join(timeout=2)
                catalog_thread.join(timeout=2)
                access.disable()
                app.state.duel_tracker.close()
                thread.join(timeout=2)
                app.state.card_images.close()
                if close_providers := getattr(deck_ai_providers, "close", None):
                    await asyncio.to_thread(close_providers)
                log_event("info", "app", "session_stopped", "Serviço local encerrado.")
    app=FastAPI(title='Millennium Companion',version=APP_DISPLAY_VERSION,lifespan=lifespan)
    app.state.access = access
    asset_path = f'/assets/{APP_VERSION}'
    cache_version_cookie = f'millennium_cache_{port}'
    index_html = (BASE/'index.html').read_text(encoding='utf-8').replace('/static/', asset_path + '/')
    app.mount(asset_path, ReleaseAssets(directory=BASE/'static'), name='release_assets')
    app.mount('/static', StaticFiles(directory=BASE/'static'), name='static')
    register_diagnostics(app, access, logs)
    register_companion_routes(app, monitor, catalog, access)
    register_deck_routes(app, monitor, catalog)
    register_deck_ai(app, monitor, catalog, access, deck_ai_providers)
    register_deck_ai_provider_routes(app, access, deck_ai_providers)
    register_pack_routes(app, monitor, catalog)
    openings = register_booster_routes(app, monitor, catalog, access)
    app.state.booster_fifo = register_booster_fifo(app, monitor, openings)
    register_campaign_art(app, monitor.store)
    register_duel_tracker(app, monitor, catalog, game_reader=GameDuelReader())
    register_save_source(app, monitor, catalog, access, save_source)
    @app.get('/',include_in_schema=False)
    def index(request: Request):
        response = HTMLResponse(index_html, headers={'Cache-Control': 'no-store'})
        if request.cookies.get(cache_version_cookie) != APP_VERSION:
            if request.state.is_local:
                response.headers['Clear-Site-Data'] = '"cache"'
            response.set_cookie(cache_version_cookie, APP_VERSION, max_age=31536000, httponly=True)
        return response
    @app.get('/api/state')
    def state():return public_state()
    @app.get('/api/history')
    def history(limit:int=Query(100,ge=1,le=1000),before:int|None=None):return monitor.store.events(limit,before)
    @app.get('/api/activity')
    def activity(category: ActivityCategory = 'all', evidence: ActivityEvidence = 'all',
                 limit: int = Query(40, ge=1, le=100), before: int | None = Query(None, ge=1)):
        with monitor.lock:
            store = monitor.store
        return activity_page(store, category=category, evidence=evidence, limit=limit, before=before)
    @app.get('/api/collection')
    def collection():
        raw = monitor.data()
        return project_inventory(raw, catalog) if raw else None
    @app.get('/api/stats')
    def stats():
        data=monitor.data();return {'stats':data['stats'],'duels':data['duels']} if data else None
    @app.get('/api/campaign')
    def campaign():
        return monitor.data().get('campaign')
    @app.get('/api/duel-tracker/statistics')
    def duel_statistics():
        with monitor.lock:
            profile = monitor.store.profile
        return app.state.duel_tracker.statistics_for(profile)
    @app.get('/api/duel-tracker/journal/{duel_id}/logs')
    def match_program_logs(request: Request, duel_id: str):
        if not request.state.is_local or not access.same_origin(request):
            raise HTTPException(403, 'Abra os registros no computador do Companion.')
        if len(duel_id) != 32 or any(char not in '0123456789abcdef' for char in duel_id):
            raise HTTPException(404, 'Partida indisponível neste perfil.')
        tracker = app.state.duel_tracker
        with monitor.lock, tracker.connect() as journal:
            profile = monitor.store.profile
            if journal.execute('SELECT 1 FROM duels WHERE profile=? AND id=?', (profile, duel_id)).fetchone() is None:
                raise HTTPException(404, 'Partida indisponível neste perfil.')
            try:
                items = logs.duel_events(duel_id) if logs is not None else []
            except (OSError, sqlite3.Error) as error:
                raise HTTPException(503, 'Não foi possível ler os logs desta partida.') from error
            return {'items': items}
    @app.get('/api/gallery')
    def gallery(response: Response, q: str = Query('', max_length=100),
                by: Literal['all', 'card', 'duelist'] = 'all'):
        response.headers['Cache-Control'] = 'no-store'
        with monitor.lock:
            profile, snapshot = monitor.store.profile, monitor.data()
        return gallery_for_profile(catalog, snapshot, profile, app.state.duel_tracker, query=q, by=by)
    @app.get('/api/gallery/{character_id}')
    def character(character_id: int):
        with monitor.lock:
            profile, snapshot = monitor.store.profile, monitor.data()
        tracker = app.state.duel_tracker
        detail = gallery_detail(catalog, snapshot, character_id, tracker.gallery_win_ids(profile))
        if detail is None:
            raise HTTPException(404, 'Duelista trancado ou indisponível.')
        return {**detail, 'journal': tracker.gallery_stats(profile, character_id)}
    @app.get('/api/decks')
    def decks():
        return (public_state()["data"] or {}).get("decks")
    @app.get('/api/unlocks')
    def unlocks():
        return monitor.data().get('unlocks')
    @app.websocket('/ws')
    async def websocket(ws:WebSocket):
        location = access.host_type(ws)
        if not location or not access.same_origin(ws) or (
            location == 'lan' and not access.valid_secret(ws.cookies.get(COOKIE, ''))
        ):
            await ws.close(code=1008);return
        await ws.accept()
        await asyncio.to_thread(log_event, "info", "devices", "stream_connected",
                                "Canal de atualizações conectado.", client=location)
        last = -1
        next_presence = 0
        try:
            while True:
                if location == 'lan' and not access.valid_secret(ws.cookies.get(COOKIE, '')):
                    await ws.close(code=1008)
                    return
                if monitor.revision != last:
                    state = await asyncio.to_thread(public_state)
                    await ws.send_json(state)
                    last = state['revision']
                if location == 'lan' and time.monotonic() >= next_presence:
                    access.seen(ws)
                    next_presence = time.monotonic() + 10
                try:
                    event = await asyncio.wait_for(ws.receive(), timeout=.15)
                    if event['type'] == 'websocket.disconnect':
                        return
                except asyncio.TimeoutError:
                    pass
        except (WebSocketDisconnect,RuntimeError,ConnectionError):pass
        finally:
            await asyncio.to_thread(log_event, "debug", "devices", "stream_disconnected",
                                    "Canal de atualizações encerrado.", client=location)
    return app

class DesktopServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started and not self.should_exit:
            try:
                print(f'MILLENNIUM_READY {self.config.port}', flush=True)
            except BrokenPipeError:
                self.should_exit = True

    def stop_with_parent(self):
        try:
            sys.stdin.readline()
        except (AttributeError, OSError, ValueError):
            pass
        self.should_exit = True


def main():
    parser=argparse.ArgumentParser(description='Millennium Companion')
    parser.add_argument('--save',type=Path,help='Arquivo savegame.dat; padrão: localizar automaticamente')
    parser.add_argument('--db',type=Path,default=default_db(),help='Banco de histórico local')
    parser.add_argument('--port',type=int,default=DEFAULT_PORT)
    parser.add_argument('--game-dir',type=Path,help='Pasta de instalação do Legacy of the Duelist: Link Evolution')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--desktop', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--import-v1',type=Path,help='Importar histórico de teste anterior, quando existente')
    args=parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('A porta deve estar entre 1 e 65535.')
    preferences = SourcePreferences(args.db)
    selected = preferences.load() or Source('manual' if args.save else 'auto', args.save, args.game_dir)
    catalog_started = time.perf_counter()
    source, catalog = load_startup_catalog(selected)
    catalog_ms = round((time.perf_counter() - catalog_started) * 1000)
    save = source.path
    monitor = Monitor(save or args.db.parent / 'awaiting-steam-save', args.db,
                      args.import_v1, auto_discover=save is None)
    if catalog.packs and source.game_directory != selected.game_directory:
        cached = Source(selected.mode, selected.path, source.game_directory, source.manual_game_directory)
        try:
            preferences.save(cached)
        except OSError:
            LOGGER.debug('Não foi possível registrar a pasta do catálogo.', exc_info=True)
    app = create_app(monitor, catalog, args.port, save_source=source, desktop=args.desktop, catalog_ms=catalog_ms)
    if args.desktop:
        server = DesktopServer(uvicorn.Config(app, host='127.0.0.1', port=args.port,
                                             log_level='warning', proxy_headers=False,
                                             timeout_graceful_shutdown=2))
        threading.Thread(target=server.stop_with_parent, name='desktop-lifetime', daemon=True).start()
        server.run()
        return
    url = f'http://127.0.0.1:{args.port}/'
    print(f'Millennium Companion: {url}\nCtrl+C para encerrar.', flush=True)
    if not args.no_browser:
        threading.Timer(1.1, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='warning', proxy_headers=False)

if __name__=='__main__':main()
