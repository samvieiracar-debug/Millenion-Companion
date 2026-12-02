"""Draw from the installed booster pools and journal explicit save writes."""

from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
import json
from random import SystemRandom
import sqlite3
import struct
from typing import Annotated
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictBool, StrictInt

from game_session import SessionError, session_digest
from inventory import project_inventory
from local_access import COOKIE
from pack_routes import PACK_SLOTS, unlock_state
from program_logs import log_event
from save_reader import CARD_CAPACITY, CARD_OFFSET, now, parse_save, read_stable, save_crc
import save_slots


DP_OFFSET = 0xFE8
COPY_MASK = 0b111
COPY_LIMIT = 3
SHOP_UNLOCK = 4
# Real shop boosters have positive IDs. The journal keeps its legacy schema.
CART_PACK_ID = -1
RARITIES = ("common", "rare")
HEX_DIGEST = r"^[0-9a-f]{64}$"
OPERATION_KEY = r"^[A-Za-z0-9_.:-]{8,128}$"
MODEL = {
    "id": "companion-local-v2",
    "common_draws": PACK_SLOTS[0],
    "rare_draws": PACK_SLOTS[1],
    "base_weight": 10,
    "repeat_weight": 1,
    "repeat_from_owned": COPY_LIMIT,
    "with_replacement": True,
    "weights_snapshot": "per_booster",
    "native_rng": False,
}
DRAW = SystemRandom()
CARD_FACTS = ("type", "level", "rank", "link", "attack", "defense", "attack_state", "defense_state")
FIFO_FIELDS = ("fifo", "approved_version", "fifo_predecessors")

SCHEMA = """
CREATE TABLE IF NOT EXISTS booster_openings(
    receipt_id TEXT NOT NULL UNIQUE,
    profile TEXT NOT NULL,
    operation_key TEXT NOT NULL,
    pack_id INTEGER NOT NULL,
    before_digest TEXT NOT NULL,
    after_digest TEXT NOT NULL,
    state TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(profile, operation_key)
);
CREATE INDEX IF NOT EXISTS booster_openings_digest ON booster_openings(profile, after_digest);
CREATE UNIQUE INDEX IF NOT EXISTS booster_openings_pending ON booster_openings(profile) WHERE state='pending';
CREATE UNIQUE INDEX IF NOT EXISTS booster_openings_queued ON booster_openings(profile) WHERE state='queued';
CREATE INDEX IF NOT EXISTS booster_openings_fifo_active ON booster_openings(profile)
    WHERE json_extract(payload, '$.fifo') AND state IN ('fifo','queued','pending','uncertain','applied');
"""


class CommitOpening(BaseModel):
    idempotency_key: str = Field(pattern=OPERATION_KEY)
    version: str = Field(pattern=HEX_DIGEST)
    profile: str = Field(pattern=HEX_DIGEST)


class Cart(BaseModel):
    packs: list[Annotated[StrictInt, Field(gt=0)]] = Field(min_length=1)


class CommitCart(Cart, CommitOpening):
    total_dp: StrictInt = Field(gt=0)
    reveal_waiting: StrictBool = False


class ToggleRemote(BaseModel):
    enabled: StrictBool
    profile: str | None = Field(default=None, pattern=HEX_DIGEST)


class OpeningError(Exception):
    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code = code
        self.status = status


def result_uncertain():
    return OpeningError("result_uncertain", "Resultado pendente. Consulte o mesmo recibo antes de repetir a abertura.", 503)


def response(run, *args, failure_action=None, **kwargs):
    try:
        return run(*args, **kwargs)
    except save_slots.SaveWriteConflict as error:
        failure = OpeningError("save_conflict", str(error))
    except (OSError, sqlite3.Error):
        failure = result_uncertain()
    except OpeningError as error:
        failure = error
    if failure_action is not None:
        log_event("error" if failure.status >= 500 else "warning", "boosters", "operation_rejected",
                  "A operação de boosters foi interrompida.", action=failure_action,
                  code=failure.code, status=failure.status)
    return JSONResponse({"ok": False, "error": str(failure), "code": failure.code}, status_code=failure.status)


def read_current(save):
    try:
        original, _, version = read_stable(save)
    except (OSError, ValueError) as error:
        raise OpeningError("save_unavailable", "Aguarde a leitura do save do jogo.") from error
    try:
        parsed = parse_save(original)
    except ValueError as error:
        raise OpeningError("save_corrupt", str(error)) from error
    return original, version, parsed


def local_pool(pack, field, cards):
    pool = tuple(pack.get(field, ()))
    if not pool or any(type(card_id) is not int or not 0 < card_id < CARD_CAPACITY or card_id not in cards
                       for card_id in pool):
        raise OpeningError("pack_unavailable", "Os pools locais deste booster estão indisponíveis.")
    return pool


def draw_from_inventory(pools, counts, names, *, complete, weight_counts=None):
    drawn = []
    weight_counts = counts if weight_counts is None else weight_counts
    # The Steam build builds both weighted pools from the raw save before adding any cards.
    weights_by_pool = [[MODEL["repeat_weight"] if weight_counts.get(str(card), 0) >= COPY_LIMIT else MODEL["base_weight"]
                        for card in pool] for pool in pools]
    for rarity, pool, slots, weights in zip(RARITIES, pools, PACK_SLOTS, weights_by_pool):
        for _ in range(slots):
            card_id, = DRAW.choices(pool, weights=weights)
            key = str(card_id)
            before = counts.get(key, 0)
            after = counts[key] = min(COPY_LIMIT, before + 1)
            if weight_counts is not counts and after > before:
                weight_counts[key] = min(COPY_LIMIT, weight_counts.get(key, 0) + 1)
            drawn.append({"id": card_id, "name": names[card_id]["name"], "rarity": rarity,
                          "credited": after > before if complete else None,
                          "owned_before": before if complete else None,
                          "owned_after": after if complete else None})
    return drawn


def pack_name(pack):
    return pack.get("name") or f"#{pack['id']}"


def draw_boosters(selection, inventory, names, *, raw_owned):
    counts = inventory["owned"].copy()
    weight_counts = raw_owned.copy()
    complete = inventory["inventory_status"] == "complete"
    return [
        {"pack_id": pack["id"], "pack_name": pack_name(pack), "cost_dp": pack["price"],
         "cards": draw_from_inventory(pools, counts, names, complete=complete, weight_counts=weight_counts)}
        for pack, pools in selection
    ]


def apply_receipt(original, receipt):
    updated = bytearray(original)
    struct.pack_into("<q", updated, DP_OFFSET, receipt["dp_after"])
    for card in receipt["cards"]:
        if card["credited"]:
            index = CARD_OFFSET + card["id"]
            value = updated[index]
            updated[index] = (value & ~COPY_MASK) | ((value & COPY_MASK) + 1)
    struct.pack_into("<I", updated, 12, save_crc(updated))
    return bytes(updated)


def companion_receipt_for_digest(db, digest, profile, raw=None):
    """Associate an observed save with its journal and persist that proof of writing."""
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='booster_openings'").fetchone()
    if not exists:
        return None
    row = db.execute("""
        SELECT receipt_id, state, payload FROM booster_openings
        WHERE profile=? AND after_digest=? AND state IN ('committed', 'pending', 'uncertain', 'applied', 'unverified')
        ORDER BY rowid DESC LIMIT 1
    """, (profile, digest)).fetchone()
    if row is None and raw is not None:
        row = db.execute("""
            SELECT receipt_id, state, payload FROM booster_openings
            WHERE profile=? AND state IN ('pending', 'uncertain', 'applied', 'unverified')
              AND json_extract(payload, '$.session_digest')=?
            ORDER BY rowid DESC LIMIT 1
        """, (profile, session_digest(raw))).fetchone()
    if row is None:
        return None
    payload = json.loads(row[2])
    if row[1] != "committed":
        if "version" in payload:
            payload["version"] = digest
        db.execute("UPDATE booster_openings SET state='committed', after_digest=?, payload=? WHERE receipt_id=?",
                   (digest, json.dumps(payload, ensure_ascii=False), row[0]))
        log_booster_evidence(payload, "monitor")
    return {key: value for key, value in payload.items() if key not in FIFO_FIELDS}


def receipt_row(store, key):
    with store.connect() as db:
        return db.execute("SELECT * FROM booster_openings WHERE profile=? AND operation_key=?",
                          (store.profile, key)).fetchone()


def set_receipt_state(store, receipt_id, state, *, only=None):
    with store.connect() as db:
        return db.execute("""
            UPDATE booster_openings SET state=?
            WHERE receipt_id=? AND state IN ('queued', 'pending', 'uncertain', 'applied')
              AND (? IS NULL OR state=?)
        """, (state, receipt_id, only, only)).rowcount


def log_booster_evidence(receipt, source):
    log_event("info", "boosters", "opening_confirmed", "Abertura confirmada no arquivo do jogo.",
              source=source, pack_count=len(receipt.get("boosters") or [receipt]),
              card_count=len(receipt.get("cards") or ()), dp_cost=receipt.get("cost_dp"))


def retire_previous_attempt(db, profile, current):
    db.execute("""
        UPDATE booster_openings SET state=CASE WHEN before_digest=? THEN 'superseded' ELSE 'uncertain' END
        WHERE profile=? AND state='pending'
    """, (current, profile))


def receipt_result(receipt, *, replayed, persistence="save"):
    return {"ok": True, "committed": persistence in ("save", "session", "observed"),
            "replayed": replayed, "persistence": persistence,
            **{key: value for key, value in receipt.items()
               if key not in ("session_digest", "reveal_waiting", *FIFO_FIELDS)}}


def receipt_matches(receipt, current, version):
    return (receipt.get("version") == version or
            (receipt.get("session_digest") is not None and receipt["session_digest"] == session_digest(current)))


def confirm_receipt(store, receipt, version):
    if version != receipt["version"]:
        receipt["version"] = version
        with store.connect() as db:
            saved = db.execute("""UPDATE booster_openings SET after_digest=?, payload=?, state='committed'
                          WHERE receipt_id=? AND state IN ('pending', 'uncertain', 'applied')""",
                       (version, json.dumps(receipt, ensure_ascii=False), receipt["receipt_id"])).rowcount
    else:
        saved = set_receipt_state(store, receipt["receipt_id"], "committed")
    if saved:
        log_booster_evidence(receipt, "write_verification")


def matches_snapshot_transition(receipt, before, after):
    added = Counter(str(card["id"]) for card in receipt["cards"] if card["credited"] is True)
    if not added or before["dp"] != receipt["dp_before"] or after["dp"] != receipt["dp_after"]:
        return False
    inventory = before["collection"]
    owned = inventory["owned"].copy()
    for card_id, quantity in added.items():
        owned[card_id] = owned.get(card_id, 0) + quantity
    expected = {**before, "dp": receipt["dp_after"], "collection": {
        **inventory, "owned": owned, "distinct": len(owned), "copies": sum(owned.values()),
    }}
    return expected == after


def recover_snapshot_receipt(store, row, receipt):
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        before = db.execute("""SELECT id, payload FROM snapshots
            WHERE profile=? AND digest=? AND detected_at<=? ORDER BY id DESC LIMIT 1""",
            (store.profile, row["before_digest"], receipt["created_at"])).fetchone()
        if before is None:
            return None
        after = db.execute("""SELECT id, digest, detected_at, payload FROM snapshots
            WHERE profile=? AND id>? AND digest<>? ORDER BY id LIMIT 1""",
            (store.profile, before["id"], row["before_digest"])).fetchone()
        if after is None or after["detected_at"] < receipt["created_at"]:
            return None
        if not matches_snapshot_transition(receipt, json.loads(before["payload"]), json.loads(after["payload"])):
            return None
        claimed = db.execute("""SELECT 1 FROM booster_openings
            WHERE profile=? AND after_digest=? AND state='committed' AND receipt_id<>?""",
            (store.profile, after["digest"], receipt["receipt_id"])).fetchone()
        if claimed:
            return None
        recovered = {**receipt, "version": after["digest"], "evidence": "snapshot"}
        saved = db.execute("""UPDATE booster_openings SET state='committed', after_digest=?, payload=?
            WHERE receipt_id=? AND state IN ('pending', 'uncertain', 'applied')""",
            (after["digest"], json.dumps(recovered, ensure_ascii=False), receipt["receipt_id"])).rowcount
        if not saved:
            return None
        event = db.execute("""SELECT id, payload FROM events
            WHERE profile=? AND snapshot_id=? AND origin='monitor' AND unique_key IS NULL""",
            (store.profile, after["id"])).fetchone()
        if event:
            change = json.loads(event["payload"])
            change["tags"] = [tag for tag in change["tags"] if tag != "possible_pack"]
            change["booster_opening"] = {key: value for key, value in recovered.items() if key not in FIFO_FIELDS}
            db.execute("""UPDATE events SET origin='companion', unique_key=?, payload=? WHERE id=?""",
                ("booster:" + receipt["receipt_id"], json.dumps(change, ensure_ascii=False), event["id"]))
    log_booster_evidence(recovered, "snapshot_recovery")
    return recovered


def pack_unlocked(pack, parsed):
    return bool(parsed["unlocks"]["content_flags"] & SHOP_UNLOCK) and unlock_state(pack, parsed) == "unlocked"


def eligibility(packs, parsed, inventory, total_dp, *, cart):
    if inventory["inventory_status"] != "complete":
        raise OpeningError("starter_unavailable", "A abertura exige os dados completos das cartas iniciais.")
    if not parsed["unlocks"]["content_flags"] & SHOP_UNLOCK:
        raise OpeningError("shop_locked", "Desbloqueie a Loja de Cartas no jogo.")
    if not all(pack_unlocked(pack, parsed) for pack in packs):
        message = "Desbloqueie todos os boosters do carrinho no jogo." if cart else "Desbloqueie este booster no jogo."
        raise OpeningError("pack_locked", message)
    if parsed["dp"] < total_dp:
        message = "Saldo de DP insuficiente para abrir o carrinho." if cart else "Saldo de DP insuficiente para abrir este booster."
        raise OpeningError("insufficient_dp", message)


class BoosterOpenings:
    def __init__(self, monitor, catalog, access):
        self.monitor = monitor
        self.catalog = catalog
        self.access = access
        self.remote_grant = None
        with monitor.store.connect() as db:
            db.executescript(SCHEMA)

    def pack(self, pack_id):
        pack = next((item for item in self.catalog.packs if item["id"] == pack_id), None)
        if pack is None:
            raise OpeningError("pack_missing", "Booster não encontrado no catálogo local.", 404)
        if type(pack.get("price")) is not int or pack["price"] <= 0:
            raise OpeningError("pack_unavailable", "O preço local deste booster está indisponível.")
        pools = tuple(local_pool(pack, field, self.catalog.cards) for field in ("common_pool", "rare_pool"))
        return pack, pools

    def select_packs(self, pack_ids):
        by_id = {pack_id: self.pack(pack_id) for pack_id in dict.fromkeys(pack_ids)}
        return [by_id[pack_id] for pack_id in pack_ids]

    def location(self, request):
        location = self.access.host_type(request)
        if not location or not self.access.same_origin(request):
            raise OpeningError("access_denied", "Abra o Companion neste computador ou use o pareamento.", 403)
        if location == "lan" and not self.access.valid_secret(request.cookies.get(COOKIE, "")):
            raise OpeningError("pairing_expired", "Abra o link atual de pareamento no computador.", 401)
        return location

    def active_receipt_snapshot(self, save, receipt, disk_version, before_version):
        session_version = receipt.get("session_digest")
        if not session_version or before_version != disk_version:
            return None
        try:
            with save_slots.save_session(save, getattr(self.catalog, "game_dir", None)) as session:
                return session.confirmed_snapshot(session_version) if session is not None else None
        except (save_slots.SaveWriteConflict, SessionError):
            return None

    def live_snapshot(self, store, save, raw_disk, disk_version):
        with store.connect() as db:
            row = db.execute("""
                SELECT state, before_digest, payload FROM booster_openings
                WHERE profile=? AND before_digest=? AND state IN ('pending', 'uncertain', 'applied')
                  AND json_extract(payload, '$.session_digest') IS NOT NULL
                ORDER BY rowid DESC LIMIT 1
            """, (store.profile, disk_version)).fetchone()
        if row is None:
            return None
        receipt = json.loads(row["payload"])
        if receipt_matches(receipt, raw_disk, disk_version):
            return None
        snapshot = self.active_receipt_snapshot(save, receipt, disk_version, row["before_digest"])
        if snapshot is None:
            return None
        if row["state"] != "applied":
            set_receipt_state(store, receipt["receipt_id"], "applied")
        return parse_save(snapshot)

    def observed_result(self, store, save, row, receipt, current, version):
        if receipt_matches(receipt, current, version):
            confirm_receipt(store, receipt, version)
            return receipt_result(receipt, replayed=True)
        if self.active_receipt_snapshot(save, receipt, version, row["before_digest"]) is not None:
            set_receipt_state(store, receipt["receipt_id"], "applied")
            return receipt_result(receipt, replayed=True, persistence="session")
        if version != row["before_digest"]:
            recovered = recover_snapshot_receipt(store, row, receipt)
            if recovered is not None:
                self.monitor.revision += 1
                return receipt_result(recovered, replayed=True)
        if row["state"] == "applied":
            return receipt_result(receipt, replayed=True, persistence="observed")
        return None

    def remote_enabled(self, store):
        if self.remote_grant != (store, self.access.secret) or not self.access.server or not self.access.secret:
            self.remote_grant = None
        return self.remote_grant is not None

    def remote(self, request, body=None):
        with self.monitor.lock, self.access.lock:
            store = self.monitor.store
            local = self.location(request) == "local"
            paired = bool(self.access.server and self.access.secret)
            if body is not None:
                if not local:
                    raise OpeningError("host_required", "Altere a permissão pelo computador.", 403)
                if body.profile is not None and body.profile != store.profile:
                    raise OpeningError("profile_changed", "O perfil do save mudou. Atualize a permissão.")
                if body.enabled and not paired:
                    raise OpeningError("pairing_expired", "Ative o pareamento antes de liberar a gravação pelo celular.")
                self.remote_grant = (store, self.access.secret) if body.enabled else None
                log_event("info", "boosters", "remote_permission_changed",
                          "Permissão de abertura pelo celular alterada.", remote=body.enabled)
            return {"ok": True, "enabled": self.remote_enabled(store), "profile": store.profile,
                    "local": local, "pairing_enabled": paired}

    def quote(self, pack_ids, request, *, cart=False):
        packs = [pack for pack, _ in self.select_packs(pack_ids)]
        total_dp = sum(pack["price"] for pack in packs)
        with self.monitor.lock:
            remote = self.remote(request)
            store, save = self.monitor.store, self.monitor.save
        result = {"ok": True, "profile": store.profile, "version": None, "dp": None, "dp_after": None,
                  "can_commit": False, "can_queue": False, "reason": None, "code": None, "model": MODEL, "game_open": None,
                  "remote_enabled": remote["enabled"]}
        summaries = [{"id": pack["id"], "name": pack_name(pack), "price": pack["price"], "unlocked": None}
                     for pack in packs]
        if cart:
            result.update(packs=summaries, total_dp=total_dp)
        else:
            result.update(pack_id=pack_ids[0], price=total_dp, unlocked=None)
        try:
            original, version, parsed = read_current(save)
            inventory = project_inventory(parsed, self.catalog)
            dp = parsed["dp"]
            result.update(version=version, dp=dp, dp_after=dp - total_dp if dp >= total_dp else None)
            for summary, pack in zip(summaries, packs):
                summary["unlocked"] = pack_unlocked(pack, parsed)
            if not cart:
                result["unlocked"] = summaries[0]["unlocked"]
            eligibility(packs, parsed, inventory, total_dp, cart=cart)
            if not remote["local"] and not result["remote_enabled"]:
                raise OpeningError("remote_disabled", "Libere a gravação pelo celular no computador.", 403)
            try:
                with save_slots.save_session(save, getattr(self.catalog, "game_dir", None)) as session:
                    result["game_open"] = session is not None
                    if session is not None:
                        session.current(original)
            except save_slots.GameRunning as error:
                result["game_open"] = True
                raise OpeningError("game_not_closed", str(error)) from error
            except save_slots.SaveWriteConflict as error:
                raise OpeningError("game_not_closed", str(error)) from error
            except SessionError as error:
                if error.code == "waiting_menu":
                    active = self.live_snapshot(store, save, original, version)
                    if active is not None:
                        balance = active["dp"]
                        result.update(game_open=True, dp=balance,
                                      dp_after=balance - total_dp if balance >= total_dp else None)
                        raise OpeningError("awaiting_save", "O saldo já mudou no jogo. A próxima compra fica disponível quando ele gravar o save.") from error
                result.update(game_open=True, can_queue=error.code == "waiting_menu")
                raise OpeningError(error.code, str(error)) from error
            result["can_commit"] = True
        except OpeningError as error:
            result.update(reason=str(error), code=error.code)
        return result

    def simulate(self, pack_ids, request, *, cart=False):
        self.location(request)
        selection = self.select_packs(pack_ids)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
        try:
            _, version, parsed = read_current(save)
        except OpeningError:
            version, parsed = None, {}
        inventory = project_inventory(parsed, self.catalog)
        result = {"ok": True, "profile": store.profile, "version": version, "committed": False, "model": MODEL}
        boosters = draw_boosters(selection, inventory, self.catalog.cards, raw_owned=parsed.get("collection", {}).get("owned", {}))
        if not cart:
            cards = boosters[0]["cards"]
            log_event("info", "boosters", "opening_simulated", "Abertura simulada.",
                      pack_count=1, pack_id=pack_ids[0], card_count=len(cards))
            return result | {"pack_id": pack_ids[0], "cards": cards}
        log_event("info", "boosters", "opening_simulated", "Abertura simulada.",
                  pack_count=len(boosters), card_count=sum(len(booster["cards"]) for booster in boosters))
        total_dp = sum(booster["cost_dp"] for booster in boosters)
        dp = parsed.get("dp")
        return result | {
            "boosters": boosters, "cards": [card for booster in boosters for card in booster["cards"]],
            "cost_dp": total_dp, "dp_before": dp,
            "dp_after": dp - total_dp if dp is not None and dp >= total_dp else None,
        }

    def receipt(self, pack_id, key, profile, request, *, cart=False):
        self.location(request)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
            if store.profile != profile:
                raise OpeningError("profile_changed", "O perfil do save mudou. Volte ao perfil da abertura.")
            row = receipt_row(store, key)
            if (row is None or row["pack_id"] != pack_id or (pack_id == CART_PACK_ID and not cart)
                    or json.loads(row["payload"]).get("fifo")):
                raise OpeningError("receipt_missing", "Recibo ainda indisponível.", 404)
            if row["state"] == "committed":
                return receipt_result(json.loads(row["payload"]), replayed=True)
            if row["state"] == "superseded":
                raise OpeningError("idempotency_conflict", "Esta abertura foi substituída por outra confirmação.")
            if row["state"] == "cancelled":
                raise OpeningError("reservation_cancelled", "A gravação desta abertura foi cancelada.")
            result = self.read_receipt(store, save, row)
        self.monitor.request_booster_check()
        self.monitor.tick()
        return result

    def latest_receipt(self, request):
        location = self.location(request)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
            with self.access.lock:
                can_resume = location == "local" or self.remote_enabled(store)
            with store.connect() as db:
                row = db.execute("""
                    SELECT * FROM booster_openings WHERE profile=? AND state NOT IN ('superseded', 'cancelled')
                    AND NOT COALESCE(json_extract(payload, '$.fifo'), 0)
                    AND (? OR (state <> 'queued' AND (state NOT IN ('pending', 'uncertain')
                         OR NOT COALESCE(json_extract(payload, '$.reveal_waiting'), 0))))
                    ORDER BY rowid DESC LIMIT 1
                """, (store.profile, can_resume)).fetchone()
            if row is None:
                raise OpeningError("receipt_missing", "Nenhuma abertura registrada.", 404)
            try:
                result = self.read_receipt(store, save, row)
            except OpeningError as error:
                if error.code not in ("receipt_stale", "version_changed", "reservation_cancelled"):
                    raise
                with store.connect() as db:
                    previous = db.execute("""SELECT * FROM booster_openings WHERE profile=?
                        AND NOT COALESCE(json_extract(payload, '$.fifo'), 0)
                        AND state IN ('committed', 'applied') ORDER BY rowid DESC LIMIT 1""", (store.profile,)).fetchone()
                if previous is None:
                    raise OpeningError("receipt_missing", "Nenhuma abertura confirmada.", 404) from error
                result = self.read_receipt(store, save, previous)
            if can_resume and result["persistence"] in ("queued", "unconfirmed"):
                result["reservation"] = {
                    "packs": [booster["pack_id"] for booster in result["boosters"]],
                    "total_dp": result["cost_dp"], "profile": store.profile, "version": row["before_digest"],
                    "idempotency_key": row["operation_key"], "reveal_waiting": True,
                }
        if result["persistence"] == "session":
            self.monitor.request_booster_check()
            self.monitor.tick()
        return result

    def describe_cards(self, result):
        facts = {}
        for identity in dict.fromkeys(card["id"] for card in result["cards"]):
            card = self.catalog.cards.get(identity, {})
            facts[identity] = {key: card[key] for key in CARD_FACTS if key in card}
        return {**result, "card_info": facts}

    def read_receipt(self, store, save, row):
        receipt = json.loads(row["payload"])
        unconfirmed = row["state"] == "uncertain" and receipt.get("reveal_waiting")
        if row["state"] == "committed":
            return receipt_result(receipt, replayed=True)
        if row["state"] == "cancelled":
            raise OpeningError("reservation_cancelled", "A gravação desta abertura foi cancelada.")
        if row["state"] == "superseded":
            raise OpeningError("idempotency_conflict", "Esta abertura foi substituída por outra confirmação.")
        if row["state"] == "unverified":
            raise OpeningError("receipt_stale", "A abertura ficou sem confirmação no save e foi encerrada.")
        try:
            original, current, _ = read_current(save)
        except OpeningError as error:
            if row["state"] == "applied":
                return receipt_result(receipt, replayed=True, persistence="observed")
            if unconfirmed:
                return receipt_result(receipt, replayed=True, persistence="unconfirmed")
            raise result_uncertain() from error
        if row["state"] == "queued":
            if current != row["before_digest"]:
                if not set_receipt_state(store, receipt["receipt_id"], "cancelled", only="queued"):
                    return self.read_receipt(store, save, receipt_row(store, row["operation_key"]))
                raise OpeningError("version_changed", "O save mudou antes da gravação desta abertura.")
            return receipt_result(receipt, replayed=True, persistence="queued")
        observed = self.observed_result(store, save, row, receipt, original, current)
        if observed is not None:
            return observed
        if row["state"] == "pending" and current == row["before_digest"]:
            if receipt.get("reveal_waiting"):
                return receipt_result(receipt, replayed=True, persistence="queued")
            raise OpeningError("opening_pending", "A intenção foi registrada. Retome pela mesma abertura.")
        if current != row["before_digest"]:
            set_receipt_state(store, receipt["receipt_id"], "uncertain")
            raise OpeningError("receipt_stale", "O save avançou e esta abertura ficou sem confirmação.")
        if unconfirmed:
            try:
                save_slots.verify_game_closed()
                _, stable_version, _ = read_current(save)
            except (save_slots.SaveWriteConflict, OpeningError):
                pass
            else:
                if stable_version == row["before_digest"]:
                    if not set_receipt_state(store, receipt["receipt_id"], "cancelled", only="uncertain"):
                        return self.read_receipt(store, save, receipt_row(store, row["operation_key"]))
                    raise OpeningError("reservation_cancelled", "O jogo encerrou e a abertura não apareceu no save.")
            return receipt_result(receipt, replayed=True, persistence="unconfirmed")
        raise result_uncertain()

    def commit(self, pack_id, body, request):
        location = self.location(request)
        if pack_id == CART_PACK_ID and not isinstance(body, CommitCart):
            raise OpeningError("pack_missing", "Booster não encontrado no catálogo local.", 404)
        with self.monitor.lock:
            store, save = self.monitor.store, self.monitor.save
        with save_slots.game_save_lock(save):
            self.monitor.tick()
            try:
                with self.monitor.lock:
                    if store is not self.monitor.store or save != self.monitor.save or store.profile != body.profile:
                        raise OpeningError("profile_changed", "O perfil do save mudou. Confira a abertura novamente.")
                    with self.access.lock if location == "lan" else nullcontext():
                        if location == "lan":
                            self.location(request)
                            if not self.remote_enabled(store):
                                raise OpeningError("remote_disabled", "Libere a gravação pelo celular no computador.", 403)
                        return self.write(store, save, pack_id, body)
            finally:
                # Observe the replacement under the write lock even if recording its receipt was interrupted.
                self.monitor.request_booster_check()
                self.monitor.tick()

    def write(self, store, save, pack_id, body, *, queue_order=False):
        cart = isinstance(body, CommitCart)
        can_queue = cart and body.reveal_waiting
        pack_ids = body.packs if cart else [pack_id]
        row = receipt_row(store, body.idempotency_key)
        queued = row is not None and row["state"] == "queued"
        receipt = None
        if row is not None:
            if row["pack_id"] != pack_id or row["before_digest"] != body.version or row["state"] == "superseded":
                raise OpeningError("idempotency_conflict", "Esta confirmação já pertence a outra abertura.")
            receipt = json.loads(row["payload"])
            if receipt.get("fifo") and not queue_order:
                raise OpeningError("reservation_exists", "Esta abertura pertence à fila de boosters.")
            if cart and (receipt["cost_dp"] != body.total_dp
                         or [booster["pack_id"] for booster in receipt["boosters"]] != pack_ids):
                raise OpeningError("idempotency_conflict", "Esta confirmação já pertence a outra abertura.")
            if row["state"] == "committed":
                return receipt_result(receipt, replayed=True)
            if row["state"] == "cancelled":
                raise OpeningError("reservation_cancelled", "A gravação desta abertura foi cancelada.")
            if row["state"] == "unverified":
                raise OpeningError("receipt_stale", "A abertura ficou sem confirmação no save e foi encerrada.")

        try:
            original, current, parsed = read_current(save)
        except OpeningError as error:
            if row is not None:
                raise result_uncertain() from error
            raise
        if queued and current != body.version:
            set_receipt_state(store, receipt["receipt_id"], "cancelled")
            raise OpeningError("version_changed", "O save mudou antes da gravação desta abertura.")
        if row is not None and not queued:
            # The file is the recovery marker if replacement finished before the SQLite update.
            observed = self.observed_result(store, save, row, receipt, original, current)
            if observed is not None:
                return observed
            if current != body.version or row["state"] in ("uncertain", "applied"):
                set_receipt_state(store, row["receipt_id"], "uncertain")
                raise result_uncertain()
        if current != body.version:
            raise OpeningError("version_changed", "O save mudou. Confira o saldo e confirme a abertura novamente.")
        if row is None:
            with store.connect() as db:
                reserved = db.execute("""
                    SELECT 1 FROM booster_openings WHERE profile=? AND (
                        (json_extract(payload, '$.fifo') AND state IN ('fifo', 'queued', 'pending', 'applied', 'uncertain'))
                        OR (before_digest=? AND (state='queued' OR (state IN ('pending', 'uncertain')
                            AND json_extract(payload, '$.reveal_waiting')))))
                    LIMIT 1
                """, (store.profile, current)).fetchone()
                if reserved is not None:
                    raise OpeningError("reservation_exists", "Uma abertura já aguarda gravação. Retome a mesma abertura.")
                db.execute("""UPDATE booster_openings SET state='cancelled'
                    WHERE profile=? AND state='queued' AND before_digest<>?""", (store.profile, current))

        try:
            selection = self.select_packs(pack_ids)
            packs = [pack for pack, _ in selection]
            total_dp = sum(pack["price"] for pack in packs)
            if cart and total_dp != body.total_dp:
                raise OpeningError("price_changed", "O preço dos boosters mudou. Atualize o carrinho e confirme novamente.")
            inventory = project_inventory(parsed, self.catalog)
            eligibility(packs, parsed, inventory, total_dp, cart=cart)
        except OpeningError as error:
            if not queued:
                raise
            set_receipt_state(store, receipt["receipt_id"], "cancelled")
            raise OpeningError("reservation_cancelled", str(error)) from error
        try:
            with save_slots.save_session(save, getattr(self.catalog, "game_dir", None), writable=True) as session:
                if session is not None:
                    session.current(original)
                if row is None:
                    receipt, updated = self.prepare(
                        store, original, current, body.idempotency_key, pack_id, selection, total_dp, parsed, inventory,
                        session=session, reveal_waiting=can_queue,
                    )
                else:
                    updated = apply_receipt(original, receipt)
                    boosters = receipt["boosters"] if cart else [receipt]
                    if not draws_match_inventory(boosters, selection, inventory["owned"]):
                        if queued:
                            set_receipt_state(store, receipt["receipt_id"], "cancelled")
                            raise OpeningError("reservation_cancelled", "A coleção mudou antes da gravação desta abertura.")
                        raise OpeningError("save_conflict", "Os dados locais do booster mudaram desde a confirmação.")
                    attach_projection = (
                        not queued and session is not None and receipt.get("reveal_waiting")
                        and "session_digest" not in receipt
                        and receipt_matches(receipt, updated, sha256(updated).hexdigest())
                    )
                    if session is not None:
                        updated = session.projected(original, updated)
                    if queued or attach_projection:
                        receipt["version"] = sha256(updated).hexdigest()
                        if session is not None:
                            receipt["session_digest"] = session_digest(updated)
                        else:
                            receipt.pop("session_digest", None)
                        with store.connect() as db:
                            db.execute("BEGIN IMMEDIATE")
                            if queued:
                                retire_previous_attempt(db, store.profile, current)
                            activated = db.execute("""UPDATE booster_openings SET state='pending', payload=?, after_digest=?
                                WHERE receipt_id=? AND state=?""",
                                (json.dumps(receipt, ensure_ascii=False), receipt["version"], receipt["receipt_id"],
                                 row["state"])).rowcount
                            if not activated:
                                raise OpeningError("reservation_cancelled", "A gravação desta abertura foi cancelada.")
                    elif not receipt_matches(receipt, updated, sha256(updated).hexdigest()):
                        raise OpeningError("save_conflict", "Os dados locais do booster mudaram desde a confirmação.")
                _, confirmed_version = save_slots.apply_game_save(
                    session, save, store.path.parent / "save-backups", original, updated, current,
                    ((DP_OFFSET, DP_OFFSET + 8), (CARD_OFFSET, CARD_OFFSET + CARD_CAPACITY)),
                    receipt_id=receipt["receipt_id"],
                )
        except save_slots.GameRunning as error:
            raise OpeningError("game_not_closed", str(error)) from error
        except SessionError as error:
            if error.code == "waiting_menu" and (queued or (row is None and can_queue)):
                if receipt is None:
                    receipt, _ = self.prepare(store, original, current, body.idempotency_key,
                                              pack_id, selection, total_dp, parsed, inventory,
                                              queued=True, reveal_waiting=True)
                else:
                    set_receipt_state(store, receipt["receipt_id"], "queued")
                return receipt_result(receipt, replayed=queued, persistence="queued")
            if error.code == "save_uncertain":
                if set_receipt_state(store, receipt["receipt_id"], "uncertain"):
                    log_event("warning", "boosters", "opening_unconfirmed",
                              "A tentativa de gravar a abertura ficou sem confirmação.", code=error.code,
                              pack_count=len(pack_ids))
                if receipt.get("reveal_waiting"):
                    return receipt_result(receipt, replayed=row is not None, persistence="unconfirmed")
                raise result_uncertain() from error
            raise OpeningError(error.code, str(error)) from error
        if confirmed_version is None:
            set_receipt_state(store, receipt["receipt_id"], "applied")
            log_event("info", "boosters", "opening_applied_live", "Abertura aplicada à sessão do jogo.",
                      pack_count=len(pack_ids), card_count=len(receipt["cards"]), dp_cost=receipt["cost_dp"])
            return receipt_result(receipt, replayed=row is not None, persistence="session")
        confirm_receipt(store, receipt, confirmed_version)
        return receipt_result(receipt, replayed=row is not None)

    def prepare(self, store, original, current, key, pack_id, selection, total_dp, parsed, inventory, *,
                session=None, queued=False, reveal_waiting=False):
        boosters = draw_boosters(selection, inventory, self.catalog.cards, raw_owned=parsed["collection"]["owned"])
        receipt = {
            "receipt_id": uuid4().hex, "profile": store.profile, "created_at": now(), "cost_dp": total_dp,
            "dp_before": parsed["dp"], "dp_after": parsed["dp"] - total_dp, "model": MODEL,
        }
        if reveal_waiting:
            receipt["reveal_waiting"] = True
        if pack_id == CART_PACK_ID:
            receipt["boosters"] = boosters
            receipt["cards"] = [card for booster in boosters for card in booster["cards"]]
        else:
            receipt.update(boosters[0])
        updated = apply_receipt(original, receipt)
        if session is not None:
            updated = session.projected(original, updated)
            receipt["session_digest"] = session_digest(updated)
        receipt["version"] = sha256(updated).hexdigest()
        with store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            companion_receipt_for_digest(db, current, store.profile)
            # A preview has not checked writable game state yet. Leave prior receipts recoverable.
            if not queued:
                retire_previous_attempt(db, store.profile, current)
            db.execute("""
                INSERT INTO booster_openings(receipt_id, profile, operation_key, pack_id, before_digest,
                                             after_digest, state, payload) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
            """, (receipt["receipt_id"], store.profile, key, pack_id, current, receipt["version"],
                  "queued" if queued else "pending", json.dumps(receipt, ensure_ascii=False)))
        return receipt, updated


def draws_match_inventory(boosters, selection, owned):
    counts = owned.copy()
    for booster, (pack, pools) in zip(boosters, selection):
        if booster["cost_dp"] != pack["price"]:
            return False
        pool_by_rarity = dict(zip(RARITIES, map(set, pools)))
        for card in booster["cards"]:
            key = str(card["id"])
            before = counts.get(key, 0)
            after = counts[key] = min(COPY_LIMIT, before + 1)
            if (card["id"] not in pool_by_rarity[card["rarity"]]
                    or (card["owned_before"], card["owned_after"], card["credited"]) != (before, after, after > before)):
                return False
    return True


def register_booster_routes(app, monitor, catalog, access):
    openings = BoosterOpenings(monitor, catalog, access)
    monitor.observe_booster = openings.live_snapshot

    def opening_response(action, *args, failure_action=None, **kwargs):
        return response(lambda: openings.describe_cards(action(*args, **kwargs)), failure_action=failure_action)

    @app.get("/api/booster-open/remote")
    def remote_state(request: Request):
        return response(openings.remote, request)

    @app.put("/api/booster-open/remote")
    def toggle_remote(body: ToggleRemote, request: Request):
        return response(openings.remote, request, body, failure_action="remote_permission")

    @app.post("/api/booster-open/cart/quote")
    def cart_quote(body: Cart, request: Request):
        return response(openings.quote, body.packs, request, cart=True)

    @app.post("/api/booster-open/cart/simulate")
    def cart_simulate(body: Cart, request: Request):
        return opening_response(openings.simulate, body.packs, request, cart=True, failure_action="simulate")

    @app.post("/api/booster-open/cart/commit")
    def cart_commit(body: CommitCart, request: Request):
        return opening_response(openings.commit, CART_PACK_ID, body, request, failure_action="commit")

    @app.get("/api/booster-open/cart/receipt/{key}")
    def cart_receipt(key: str, profile: str, request: Request):
        return opening_response(openings.receipt, CART_PACK_ID, key, profile, request, cart=True)

    @app.get("/api/booster-open/cart/latest")
    def latest_receipt(request: Request):
        return opening_response(openings.latest_receipt, request)

    @app.get("/api/booster-open/{pack_id}/quote")
    def quote(pack_id: int, request: Request):
        return response(openings.quote, (pack_id,), request)

    @app.post("/api/booster-open/{pack_id}/simulate")
    def simulate(pack_id: int, request: Request):
        return opening_response(openings.simulate, (pack_id,), request, failure_action="simulate")

    @app.post("/api/booster-open/{pack_id}/commit")
    def commit(pack_id: int, body: CommitOpening, request: Request):
        return opening_response(openings.commit, pack_id, body, request, failure_action="commit")

    @app.get("/api/booster-open/{pack_id}/receipt/{key}")
    def receipt(pack_id: int, key: str, profile: str, request: Request):
        return opening_response(openings.receipt, pack_id, key, profile, request)

    return openings
