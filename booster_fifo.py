"""Ordered booster reservations backed by the existing save journal."""

import json
import sqlite3
from contextlib import nullcontext
from hashlib import sha256
from uuid import uuid4

from fastapi import Request

import save_slots
from booster_opening import (
    CART_PACK_ID, COPY_LIMIT, MODEL, Cart, CommitCart, OpeningError, apply_receipt,
    draw_boosters, draws_match_inventory, eligibility, pack_unlocked, read_current, receipt_matches,
    receipt_result, receipt_row, response, set_receipt_state,
)
from game_session import SessionError
from inventory import project_inventory
from program_logs import log_event
from save_reader import now


STATUS = {
    'fifo': ('waiting', 'queued'), 'queued': ('waiting', 'queued'),
    'pending': ('syncing', 'unconfirmed'), 'applied': ('syncing', 'session'),
    'uncertain': ('review', 'unconfirmed'), 'committed': ('confirmed', 'save'),
    'unverified': ('unverified', 'unconfirmed'),
    'cancelled': ('cancelled', None), 'superseded': ('cancelled', None),
}
RECENT_ORDERS = 20


def active_rows(store):
    with store.connect() as db:
        return db.execute("""SELECT * FROM booster_openings WHERE profile=?
            AND json_extract(payload, '$.fifo') AND state IN ('fifo','queued','pending','uncertain','applied')
            ORDER BY rowid""", (store.profile,)).fetchall()


def legacy_rows(store, version=None, predecessors=()):
    with store.connect() as db:
        rows = db.execute("""SELECT * FROM booster_openings WHERE profile=?
            AND NOT COALESCE(json_extract(payload, '$.fifo'), 0)
            AND state IN ('queued','pending','uncertain','applied') ORDER BY rowid""",
            (store.profile,)).fetchall()
    if version is None:
        return [row for row in rows if row['state'] != 'queued']
    return [row for row in rows if row['before_digest'] == version or row['state'] in ('queued', 'applied')
            or row['receipt_id'] in predecessors]


def project_draws(boosters, counts, raw_owned=None):
    adjusted = []
    for booster in boosters:
        cards = []
        for card in booster['cards']:
            identity = str(card['id'])
            before = counts.get(identity, 0)
            after = min(COPY_LIMIT, before + 1)
            counts[identity] = after
            if raw_owned is not None and after > before:
                raw_owned[identity] = min(COPY_LIMIT, raw_owned.get(identity, 0) + 1)
            cards.append({**card, 'owned_before': before, 'owned_after': after, 'credited': after > before})
        adjusted.append({**booster, 'cards': cards})
    return adjusted


def cancel(store, row, reason):
    with store.connect() as db:
        changed = bool(db.execute("UPDATE booster_openings SET state='cancelled' WHERE receipt_id=? AND state=?",
                                  (row['receipt_id'], row['state'])).rowcount)
    if changed:
        log_event("warning", "boosters", "queue_cancelled", "Abertura removida da fila.", reason=reason)
    return changed


class BoosterFifo:
    def __init__(self, monitor, openings):
        self.monitor = monitor
        self.openings = openings
        self.blocked_write = None

    def report_write_block(self, row, code=None):
        previous = self.blocked_write
        self.blocked_write = (row['receipt_id'], code) if code else None
        if code and self.blocked_write != previous:
            level = "info" if code in ('waiting_menu', 'game_not_closed') else "warning"
            log_event(level, "boosters", "queue_waiting", "A fila aguarda condições para gravar.",
                      code=code, state=row['state'])
        elif not code and previous and previous[0] == row['receipt_id']:
            log_event("info", "boosters", "queue_resumed", "A fila retomou a gravação.")

    def changed_profile(self, store, save, profile):
        if store is not self.monitor.store or save != self.monitor.save or store.profile != profile:
            raise OpeningError('profile_changed', 'O perfil do save mudou. Confira a fila de boosters.')

    def selection(self, pack_ids):
        selection = self.openings.select_packs(pack_ids)
        packs = [pack for pack, _ in selection]
        return selection, packs, sum(pack['price'] for pack in packs)

    def projection(self, original, version, parsed, rows):
        inventory = project_inventory(parsed, self.openings.catalog)
        counts = inventory['owned'].copy()
        raw_owned = parsed['collection']['owned'].copy()
        reserved = 0
        for row in rows:
            receipt = json.loads(row['payload'])
            if row['state'] != 'fifo':
                if receipt_matches(receipt, original, version):
                    continue
                if row['before_digest'] != version and row['state'] != 'queued':
                    raise OpeningError('result_uncertain', 'A abertura anterior ainda precisa de confirmação.')
                if row['before_digest'] != version:
                    continue
            groups = receipt.get('boosters') or [receipt]
            project_draws(groups, counts, raw_owned)
            reserved += receipt['cost_dp']
        return {**inventory, 'owned': counts, 'raw_owned': raw_owned}, reserved

    def quote(self, body, request):
        with self.monitor.lock:
            remote = self.openings.remote(request)
            store, save = self.monitor.store, self.monitor.save
            _, packs, total = self.selection(body.packs)
            rows = active_rows(store)
            summaries = [{'id': pack['id'], 'name': pack.get('name') or f"#{pack['id']}", 'price': pack['price'],
                          'unlocked': None} for pack in packs]
            result = {'ok': True, 'profile': store.profile, 'version': None, 'packs': summaries,
                      'total_dp': total, 'reserved_dp': sum(json.loads(row['payload'])['cost_dp'] for row in rows),
                      'queue_depth': len(rows), 'dp': None, 'dp_actual': None, 'dp_after': None,
                      'can_commit': False, 'can_queue': False, 'model': MODEL, 'game_open': None,
                      'code': None, 'reason': None, 'remote_enabled': remote['enabled']}
            try:
                original, version, parsed = read_current(save)
                result.update(version=version, dp_actual=parsed['dp'])
                for summary, pack in zip(summaries, packs):
                    summary['unlocked'] = pack_unlocked(pack, parsed)
                previous = self.predecessors(store, version, rows)
                inventory, reserved = self.projection(original, version, parsed, (*previous, *rows))
                available = parsed['dp'] - reserved
                result.update(reserved_dp=reserved, dp=max(0, available),
                              dp_after=available - total if available >= total else None)
                eligibility(packs, {**parsed, 'dp': available}, inventory, total, cart=True)
                if not remote['local'] and not remote['enabled']:
                    raise OpeningError('remote_disabled', 'Libere a gravação pelo celular no computador.', 403)
                result['can_queue'] = True
            except OpeningError as error:
                result.update(code=error.code, reason=str(error), dp_after=None)
            return result

    @staticmethod
    def predecessors(store, version, rows):
        adopted = {receipt_id for row in rows
                   for receipt_id in json.loads(row['payload']).get('fifo_predecessors', ())}
        return legacy_rows(store, version, adopted)

    def result(self, row, *, replayed):
        state, persistence = STATUS[row['state']]
        if state == 'cancelled':
            raise OpeningError('reservation_cancelled', 'Esta abertura saiu da fila sem confirmação de gravação.')
        receipt = json.loads(row['payload'])
        result = receipt_result(receipt, replayed=replayed, persistence=persistence)
        return self.openings.describe_cards({**result, 'idempotency_key': row['operation_key'],
                                             'queue_order': True, 'queue_state': state})

    def enqueue(self, body, request):
        location = self.openings.location(request)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
        with save_slots.game_save_lock(save), self.monitor.lock, (
            self.openings.access.lock if location == 'lan' else nullcontext()
        ):
            self.changed_profile(store, save, body.profile)
            if location == 'lan':
                self.openings.location(request)
                if not self.openings.remote_enabled(store):
                    raise OpeningError('remote_disabled', 'Libere a gravação pelo celular no computador.', 403)
            row = receipt_row(store, body.idempotency_key)
            if row is not None:
                receipt = json.loads(row['payload'])
                if (not receipt.get('fifo') or receipt.get('approved_version') != body.version
                        or receipt['cost_dp'] != body.total_dp
                        or [item['pack_id'] for item in receipt['boosters']] != body.packs):
                    raise OpeningError('idempotency_conflict', 'Esta confirmação já pertence a outra abertura.')
                return self.result(row, replayed=True)
            original, version, parsed = read_current(save)
            selection, packs, total = self.selection(body.packs)
            if total != body.total_dp:
                raise OpeningError('price_changed', 'O preço dos boosters mudou. Atualize o carrinho e confirme novamente.')
            rows = active_rows(store)
            previous = self.predecessors(store, version, rows)
            inventory, reserved = self.projection(original, version, parsed, (*previous, *rows))
            available = parsed['dp'] - reserved
            eligibility(packs, {**parsed, 'dp': available}, inventory, total, cart=True)
            boosters = draw_boosters(selection, inventory, self.openings.catalog.cards, raw_owned=inventory['raw_owned'])
            receipt = {'fifo': True, 'approved_version': body.version, 'reveal_waiting': True,
                       'fifo_predecessors': [row['receipt_id'] for row in previous],
                       'receipt_id': uuid4().hex, 'profile': store.profile, 'created_at': now(),
                       'cost_dp': total, 'dp_before': available, 'dp_after': available - total,
                       'model': MODEL, 'version': version, 'boosters': boosters,
                       'cards': [card for booster in boosters for card in booster['cards']]}
            with store.connect() as db:
                db.execute("""INSERT INTO booster_openings(receipt_id, profile, operation_key, pack_id,
                    before_digest, after_digest, state, payload) VALUES(?, ?, ?, ?, '', '', 'fifo', ?)""",
                    (receipt['receipt_id'], store.profile, body.idempotency_key, CART_PACK_ID,
                     json.dumps(receipt, ensure_ascii=False)))
            log_event("info", "boosters", "queue_reserved", "Abertura reservada na fila.",
                      location=location, pack_count=len(boosters), card_count=len(receipt['cards']),
                      dp_cost=total, queue_depth=len(rows) + 1)
            return self.result(receipt_row(store, body.idempotency_key), replayed=False)

    def list_orders(self, request):
        self.openings.location(request)
        with self.monitor.lock:
            store = self.monitor.store
            rows = active_rows(store)
            with store.connect() as db:
                recent = db.execute("""SELECT * FROM booster_openings WHERE profile=?
                    AND json_extract(payload, '$.fifo') AND state IN ('committed','unverified','cancelled','superseded')
                    ORDER BY rowid DESC LIMIT ?""", (store.profile, RECENT_ORDERS)).fetchall()
            orders = []
            reserved = 0
            for index, row in enumerate((*rows, *recent), 1):
                receipt = json.loads(row['payload'])
                position = index if index <= len(rows) else None
                if position is not None:
                    reserved += receipt['cost_dp']
                orders.append({'idempotency_key': row['operation_key'], 'receipt_id': row['receipt_id'],
                               'queue_state': STATUS[row['state']][0], 'cost_dp': receipt['cost_dp'],
                               'packs': [booster['pack_id'] for booster in receipt['boosters']], 'position': position})
            return {'ok': True, 'profile': store.profile, 'orders': orders, 'reserved_dp': reserved}

    def receipt(self, key, profile, request):
        self.openings.location(request)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
            self.changed_profile(store, save, profile)
            row = receipt_row(store, key)
            if row is None or not json.loads(row['payload']).get('fifo'):
                raise OpeningError('receipt_missing', 'Abertura indisponível.', 404)
            return self.result(row, replayed=True)

    def reconcile(self, store, save, row, receipt, original, version):
        observed = self.openings.observed_result(store, save, row, receipt, original, version)
        if observed is not None and observed['persistence'] == 'save':
            return True
        if observed is not None and observed['persistence'] == 'session':
            return False
        original_version = version == row['before_digest']
        try:
            if original_version:
                save_slots.verify_game_closed()
            else:
                with save_slots.save_session(save, getattr(self.openings.catalog, 'game_dir', None)) as session:
                    if session is not None:
                        session.current(original)
            _, stable, _ = read_current(save)
        except (save_slots.SaveWriteConflict, OpeningError, SessionError):
            pass
        else:
            if stable == version:
                if original_version:
                    return cancel(store, row, "save_unchanged")
                # The receipt is retained, but its write is never attempted again.
                changed = bool(set_receipt_state(store, row['receipt_id'], 'unverified', only=row['state']))
                if changed:
                    log_event("warning", "boosters", "queue_unverified",
                              "A abertura foi encerrada sem confirmação de gravação.")
                return changed
        if receipt.get('fifo') and row['state'] != 'uncertain':
            set_receipt_state(store, row['receipt_id'], 'uncertain', only=row['state'])
        return False

    def prepare_head(self, store, row, receipt, original, version, parsed):
        pack_ids = [booster['pack_id'] for booster in receipt['boosters']]
        selection, packs, total = self.selection(pack_ids)
        if total != receipt['cost_dp']:
            raise OpeningError('price_changed', 'O preço dos boosters mudou.')
        inventory = project_inventory(parsed, self.openings.catalog)
        eligibility(packs, parsed, inventory, total, cart=True)
        boosters = project_draws(receipt['boosters'], inventory['owned'].copy())
        if not draws_match_inventory(boosters, selection, inventory['owned']):
            raise OpeningError('save_conflict', 'O conteúdo do booster mudou desde a reserva.')
        receipt.update(created_at=now(), dp_before=parsed['dp'], dp_after=parsed['dp'] - total,
                       boosters=boosters, cards=[card for booster in boosters for card in booster['cards']])
        receipt['version'] = sha256(apply_receipt(original, receipt)).hexdigest()
        with store.connect() as db:
            return bool(db.execute("""UPDATE booster_openings SET state='queued', before_digest=?, after_digest=?, payload=?
                WHERE receipt_id=? AND state='fifo'""", (version, receipt['version'],
                json.dumps(receipt, ensure_ascii=False), row['receipt_id'])).rowcount)

    def advance_head(self, store, save, rows):
        original, version, parsed = read_current(save)
        row = rows[0]
        for predecessor in self.predecessors(store, version, rows):
            if predecessor['state'] == 'queued' and predecessor['before_digest'] != version:
                cancel(store, predecessor, "version_changed")
                continue
            row = predecessor
            break
        receipt = json.loads(row['payload'])
        if row['state'] not in ('fifo', 'queued'):
            return self.reconcile(store, save, row, receipt, original, version)
        if row['state'] == 'queued' and version != row['before_digest']:
            return cancel(store, row, "version_changed")
        try:
            with save_slots.save_session(save, getattr(self.openings.catalog, 'game_dir', None)) as session:
                if session is not None:
                    session.current(original)
        except (save_slots.SaveWriteConflict, SessionError) as error:
            reason = "game_not_closed" if isinstance(error, save_slots.GameRunning) else "save_conflict"
            self.report_write_block(row, getattr(error, 'code', reason))
            return False
        if row['state'] == 'fifo':
            try:
                if not self.prepare_head(store, row, receipt, original, version, parsed):
                    return False
            except OpeningError as error:
                return cancel(store, row, error.code)
        body = CommitCart(profile=store.profile, version=version, total_dp=receipt['cost_dp'],
                          packs=[item['pack_id'] for item in receipt['boosters']],
                          idempotency_key=row['operation_key'], reveal_waiting=True)
        try:
            result = self.openings.write(store, save, CART_PACK_ID, body, queue_order=bool(receipt.get('fifo')))
        except (OSError, sqlite3.Error, save_slots.SaveWriteConflict):
            set_receipt_state(store, row['receipt_id'], 'uncertain', only='pending')
            self.report_write_block(row, "save_uncertain")
            return False
        except OpeningError as error:
            self.report_write_block(row, error.code)
            return False
        if result['persistence'] != 'queued':
            self.report_write_block(row)
        return result['persistence'] == 'save'

    def advance(self):
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
            if not active_rows(store) and not legacy_rows(store):
                self.blocked_write = None
                return False
        with save_slots.game_save_lock(save):
            self.monitor.tick()
            try:
                with self.monitor.lock:
                    self.changed_profile(store, save, store.profile)
                    rows = active_rows(store)
                    if rows:
                        return self.advance_head(store, save, rows)
                    attempts = legacy_rows(store)
                    if not attempts:
                        return False
                    original, version, _ = read_current(save)
                    changed = False
                    for row in attempts:
                        receipt = json.loads(row['payload'])
                        changed = self.reconcile(store, save, row, receipt, original, version) or changed
                    return changed
            except (OpeningError, save_slots.SaveWriteConflict):
                return False
            finally:
                self.monitor.request_booster_check()
                self.monitor.tick()


def register_booster_fifo(app, monitor, openings):
    fifo = BoosterFifo(monitor, openings)
    path = '/api/booster-open/cart/queue'

    @app.post(path + '/quote')
    def quote(body: Cart, request: Request):
        return response(fifo.quote, body, request)

    @app.post(path)
    def queue_order(body: CommitCart, request: Request):
        return response(fifo.enqueue, body, request, failure_action="queue")

    @app.get(path)
    def queue_orders(request: Request):
        return response(fifo.list_orders, request)

    @app.get(path + '/{key}')
    def queue_receipt(key: str, profile: str, request: Request):
        return response(fifo.receipt, key, profile, request)

    return fifo
