"""Collection-aware deck tools and Link Evolution save slots."""

from collections import Counter
from hashlib import sha256
import json
import re
import struct
from typing import Annotated
from urllib.parse import quote
from uuid import uuid4

from fastapi import HTTPException, Path as RoutePath, Query, Request, Response
from pydantic import BaseModel, Field, StringConstraints

from deck_ai_threads import archive_game_thread
from duelist_gallery import gallery_detail, gallery_for_profile
from inventory import project_inventory
from program_logs import log_event
from save_reader import CARD_CAPACITY, MAX_DECK_AVATAR_ID, parse_save, read_stable, save_crc, verify_save
from save_slots import GameRunning, SaveWriteConflict, apply_game_save, game_save_lock, save_session, verify_game_closed
from game_session import SessionError

SECTIONS = {"main": 60, "extra": 15, "side": 15}
DECK_OFFSET = 0x37C8
SLOT_SIZE = 0x130
SLOT_COUNT = 32
SLOT_AVATAR_OFFSET = 0x120
DECK_TITLE_BYTES = 62
TYPE_TARGETS = {"monster": 22, "spell": 13, "trap": 5}
QUOTED_NAME = re.compile(r'"([^"\r\n]+)"|“([^”\r\n]+)”')

CardId = Annotated[int, Field(strict=True, ge=1, lt=CARD_CAPACITY)]
GameSlot = Annotated[int, Field(strict=True, ge=1, le=SLOT_COUNT)]
RecordName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
OwnerName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]
AvatarId = Annotated[int, Field(strict=True, ge=0)]
IDENTITY_FIELDS = ("owner_name", "avatar_id")


class DeckIdentity(BaseModel):
    owner_name: OwnerName | None = None
    avatar_id: AvatarId | None = None


class DeckComposition(BaseModel):
    main: list[CardId] = Field(default_factory=list, max_length=60)
    extra: list[CardId] = Field(default_factory=list, max_length=15)
    side: list[CardId] = Field(default_factory=list, max_length=15)


class DeckInput(DeckComposition, DeckIdentity):
    name: RecordName
    game_slot: GameSlot | None = None


class SuggestionInput(BaseModel):
    card_id: CardId | None = None
    deck: DeckComposition


class SaveApplyInput(BaseModel):
    slot: GameSlot
    replace: bool = Field(default=False, strict=True)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")


class CharacterSaveApplyInput(SaveApplyInput):
    profile: str = Field(min_length=1, max_length=128)


class SlotEdit(DeckInput):
    profile: str = Field(min_length=1, max_length=128)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")


def slot_boundaries(slot):
    start = DECK_OFFSET + (slot - 1) * SLOT_SIZE
    return start, start + SLOT_SIZE


def slot_revision(original, slot):
    start, end = slot_boundaries(slot)
    return sha256(original[start:end]).hexdigest()


def slot_summary(original, slot, profile):
    deck = next((item for item in checked_save(original)["decks"] if item["slot"] == slot), None)
    return {"slot": slot, "profile": profile, "version": slot_revision(original, slot), "deck": deck}


def deck_save_error(code, message, **fields):
    return HTTPException(409, {"code": code, "message": message, **fields})


class ListInput(BaseModel):
    name: RecordName
    cards: list[CardId] = Field(default_factory=list, max_length=20000)


class YdkInput(DeckIdentity):
    name: RecordName
    text: str = Field(min_length=1, max_length=12000)


class Records:
    def __init__(self, monitor):
        self.monitor = monitor
        self.revision = 0
        with monitor.store.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS companion_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile TEXT NOT NULL,
                    kind TEXT NOT NULL CHECK(kind IN ('decks', 'lists')),
                    payload TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS companion_records_profile ON companion_records(profile, kind, id)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS game_deck_identity (
                    profile TEXT NOT NULL,
                    slot INTEGER NOT NULL,
                    owner_name TEXT,
                    avatar_id INTEGER,
                    PRIMARY KEY (profile, slot)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS game_slot_confirmation (
                    profile TEXT NOT NULL,
                    slot INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (profile, slot)
                )
            """)

    def slot_confirmation(self, store, slot):
        with store.connect() as db:
            row = db.execute("SELECT payload FROM game_slot_confirmation WHERE profile=? AND slot=?",
                             (store.profile, slot)).fetchone()
        return json.loads(row["payload"]) if row else None

    def put_slot_confirmation(self, store, slot, confirmation):
        with store.connect() as db:
            db.execute("""
                INSERT INTO game_slot_confirmation (profile, slot, payload) VALUES (?, ?, ?)
                ON CONFLICT (profile, slot) DO UPDATE SET payload=excluded.payload
            """, (store.profile, slot, json.dumps(confirmation, ensure_ascii=False)))

    def decks_changed(self):
        self.revision += 1
        self.monitor.revision += 1

    def game_decks(self, decks, store):
        if not decks:
            return []
        with store.connect() as db:
            identities = {
                row["slot"]: {key: row[key] for key in IDENTITY_FIELDS if row[key] is not None}
                for row in db.execute(
                    "SELECT slot, owner_name, avatar_id FROM game_deck_identity WHERE profile=?",
                    (store.profile,),
                )
            }
        return [{**deck, **identities.get(deck["slot"], {})} for deck in decks]

    def set_game_identity(self, store, slot, identity, *, replaced=False):
        owner = identity.get("owner_name")
        avatar_id = identity.get("avatar_id")
        with store.connect() as db:
            if replaced:
                db.execute("BEGIN IMMEDIATE")
                archive_game_thread(db, store.profile, slot)
            row = db.execute(
                "SELECT owner_name, avatar_id FROM game_deck_identity WHERE profile=? AND slot=?",
                (store.profile, slot),
            ).fetchone()
            if (tuple(row) if row else (None, None)) == (owner, avatar_id):
                return
            if owner is None and avatar_id is None:
                db.execute("DELETE FROM game_deck_identity WHERE profile=? AND slot=?", (store.profile, slot))
            else:
                db.execute("""
                    INSERT INTO game_deck_identity (profile, slot, owner_name, avatar_id) VALUES (?, ?, ?, ?)
                    ON CONFLICT (profile, slot) DO UPDATE
                    SET owner_name=excluded.owner_name, avatar_id=excluded.avatar_id
                """, (store.profile, slot, owner, avatar_id))
        self.decks_changed()

    def all(self):
        result = {"decks": [], "lists": []}
        store = self.monitor.store
        with store.connect() as db:
            for row in db.execute(
                "SELECT id, kind, payload FROM companion_records WHERE profile=? ORDER BY id",
                (store.profile,),
            ):
                result[row["kind"]].append({"id": row["id"], **json.loads(row["payload"])})
        return result

    def find(self, kind, record_id, *, store=None):
        store = store if store is not None else self.monitor.store
        with store.connect() as db:
            row = db.execute(
                "SELECT payload FROM companion_records WHERE profile=? AND kind=? AND id=?",
                (store.profile, kind, record_id),
            ).fetchone()
        if row is None:
            raise HTTPException(404, "Registro não encontrado.")
        return {"id": record_id, **json.loads(row["payload"])}

    def save(self, kind, payload, record_id=None):
        content = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        store = self.monitor.store
        created = record_id is None
        with store.connect() as db:
            if record_id is None:
                record_id = db.execute(
                    "INSERT INTO companion_records(profile, kind, payload) VALUES(?, ?, ?)",
                    (store.profile, kind, content),
                ).lastrowid
            else:
                updated = db.execute(
                    "UPDATE companion_records SET payload=? WHERE profile=? AND kind=? AND id=?",
                    (content, store.profile, kind, record_id),
                ).rowcount
                if not updated:
                    raise HTTPException(404, "Registro não encontrado.")
        if kind == "decks":
            self.decks_changed()
        log_event("info", "decks", "record_saved", "Registro de baralhos e listas salvo.",
                  kind=kind, record_id=record_id, action="created" if created else "updated")
        return {"id": record_id, **payload}

    def delete(self, kind, record_id):
        with self.monitor.lock:
            store = self.monitor.store
            with store.connect() as db:
                deleted = db.execute(
                    "DELETE FROM companion_records WHERE profile=? AND kind=? AND id=?",
                    (store.profile, kind, record_id),
                ).rowcount
                if not deleted:
                    raise HTTPException(404, "Registro não encontrado.")
            if kind == "decks":
                self.decks_changed()
        log_event("info", "decks", "record_deleted", "Registro de baralhos e listas removido.",
                  kind=kind, record_id=record_id)


def deck_cards(deck):
    return Counter(card_id for section in SECTIONS for card_id in deck[section])


def validate_deck(deck, cards):
    if any(len(deck[section]) > capacity for section, capacity in SECTIONS.items()):
        raise ValueError("Número de cartas acima da capacidade de uma seção.")
    counts = deck_cards(deck)
    if any(count > 3 for count in counts.values()):
        raise ValueError("Use até três cópias de cada carta somando as três seções.")
    if cards:
        if unknown := counts.keys() - cards.keys():
            raise ValueError(f"Carta fora do catálogo: {min(unknown)}.")
        if any(cards[card_id].get("extra") for card_id in deck["main"]):
            raise ValueError("Mova as cartas do Extra Deck que estão na seção principal.")
        if any(not cards[card_id].get("extra") for card_id in deck["extra"]):
            raise ValueError("A seção Extra aceita apenas cartas do Extra Deck.")


def passcode(card):
    raw = str(card.get("passcode") or "")
    if re.fullmatch(r"[0-9]{1,8}", raw):
        return int(raw) or None
    return None


def parse_ydk(text, cards):
    codes = {}
    for card_id, card in sorted(cards.items()):
        if (code := passcode(card)) is not None:
            codes.setdefault(code, card_id)

    markers = {"#main": "main", "#extra": "extra", "!side": "side"}
    sections = {section: [] for section in SECTIONS}
    visited = set()
    section = None
    missing = []
    for lineno, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        line = line.strip()
        if line.lower() in markers:
            section = markers[line.lower()]
            if section in visited:
                raise ValueError(f"Seção repetida na linha {lineno}.")
            visited.add(section)
            continue
        if not line or line.startswith("#"):
            continue
        if section is None or not re.fullmatch(r"[0-9]{1,8}", line):
            raise ValueError(f"Linha {lineno} inválida no arquivo YDK.")
        card_id = codes.get(int(line))
        if card_id is None:
            missing.append(line)
        else:
            sections[section].append(card_id)
            if len(sections[section]) > SECTIONS[section]:
                raise ValueError(f"Limite de {SECTIONS[section]} cartas excedido na seção {section}.")
    if "main" not in visited:
        raise ValueError("O arquivo YDK precisa da seção #main.")
    if missing:
        unknown_codes = list(dict.fromkeys(missing))
        preview = ", ".join(unknown_codes[:8])
        if len(unknown_codes) > 8:
            preview += f" (+{len(unknown_codes) - 8})"
        raise ValueError(f"Códigos ausentes nesta edição do jogo: {preview}.")
    validate_deck(sections, cards)
    return sections


def export_ydk(deck, cards):
    lines = ["#created by Millennium Companion"]
    for section, marker in (("main", "#main"), ("extra", "#extra"), ("side", "!side")):
        lines.append(marker)
        for card_id in deck[section]:
            code = passcode(cards.get(card_id, {}))
            if code is None:
                raise ValueError(f"A carta {card_id} não tem código YDK no catálogo do jogo.")
            lines.append(f"{code:08d}")
    return "\n".join(lines) + "\n"


def checked_save(original):
    return parse_save(original)


def native_avatar_id(parsed, avatar_id, catalog):
    if (type(avatar_id) is int and 1 <= avatar_id <= MAX_DECK_AVATAR_ID
            and avatar_id in getattr(catalog, "characters", {}) and avatar_id in parsed["unlocks"]["avatars"]):
        return avatar_id
    return None


def encode_deck_title(name):
    return name.replace("\0", "").strip().encode("utf-16-le")


def deck_sync_details(deck, native_avatar, data, slot):
    avatar_sync = "unchanged" if deck.get("avatar_id") is None else "game" if native_avatar is not None else "companion"
    start, _ = slot_boundaries(slot)
    title = encode_deck_title(deck["name"])
    actual_name = data[start:start + 64].decode("utf-16-le", errors="replace").split("\0")[0]
    return {"avatar_sync": avatar_sync,
            "name_truncated": len(title) > DECK_TITLE_BYTES and actual_name != title.decode("utf-16-le")}


def write_slot_avatar(original, slot, avatar):
    data = bytearray(original)
    struct.pack_into("<H", data, slot_boundaries(slot)[0] + SLOT_AVATAR_OFFSET, avatar)
    struct.pack_into("<I", data, 12, save_crc(data))
    return bytes(data)


def export_save_copy(original, deck, cards, *, slot=None, replace=False, catalog=None):
    parsed = checked_save(original)
    validate_deck(deck, cards)
    if not 40 <= len(deck["main"]) <= 60:
        raise ValueError("Use de 40 a 60 cartas na seção principal para jogar.")
    owned = project_inventory(parsed, catalog)["owned"]
    if missing := [cards[card_id]["name"] for card_id, needed in deck_cards(deck).items()
                   if owned.get(str(card_id), 0) < needed]:
        preview = ", ".join(missing[:6]) + ("…" if len(missing) > 6 else "")
        raise ValueError(f"Faltam cópias na coleção: {preview}.")

    occupied = {item["slot"]: item for item in parsed["decks"]}
    if slot is None:
        for candidate in range(SLOT_COUNT):
            candidate_offset = DECK_OFFSET + candidate * SLOT_SIZE
            if not any(original[candidate_offset:candidate_offset + SLOT_SIZE]):
                slot = candidate + 1
                break
        if slot is None:
            raise ValueError("Nenhum slot vazio disponível no save.")
    if not 1 <= slot <= SLOT_COUNT:
        raise ValueError(f"Escolha um slot entre 1 e {SLOT_COUNT}.")
    if slot in occupied and not replace:
        raise ValueError(f"O slot {slot} está ocupado. Confirme a substituição para continuar.")
    offset = DECK_OFFSET + (slot - 1) * SLOT_SIZE

    # Leave space for the terminator without splitting a surrogate pair.
    title = encode_deck_title(deck["name"])
    short_name = title[:DECK_TITLE_BYTES].decode("utf-16-le", errors="ignore")
    encoded_name = short_name.encode("utf-16-le")
    if not encoded_name:
        raise ValueError("O nome do baralho não pode ficar vazio.")

    exported = bytearray(original)
    previous = occupied.get(slot)
    if previous is None or previous["name"] not in (short_name, title.decode("utf-16-le")):
        exported[offset:offset + 64] = encoded_name.ljust(64, b"\0")
    if previous is None or any(previous[section] != deck[section] or previous[section + "_count"] != len(deck[section]) for section in SECTIONS):
        struct.pack_into("<3H", exported, offset + 0x42, *(len(deck[s]) for s in SECTIONS))
        card_offset = offset + 0x48
        for section, capacity in SECTIONS.items():
            ids = deck[section]
            struct.pack_into(f"<{capacity}H", exported, card_offset, *ids, *([0] * (capacity - len(ids))))
            card_offset += 2 * capacity
    avatar = native_avatar_id(parsed, deck.get("avatar_id"), catalog)
    if avatar is None and previous is None:
        characters = getattr(catalog, "characters", {})
        avatar = next((item for item in parsed["unlocks"]["avatars"] if item and (not characters or item in characters)), None)
    if avatar is not None:
        struct.pack_into("<H", exported, offset + SLOT_AVATAR_OFFSET, avatar)
    exported[offset + 0x12C] = 1
    struct.pack_into("<I", exported, 12, save_crc(exported))
    result = next((parsed_deck for parsed_deck in parse_save(exported)["decks"]
                   if parsed_deck["slot"] == slot), None)
    if (result is None or any(result[section] != deck[section] for section in SECTIONS)
            or avatar is not None and result["owner_id"] != avatar):
        raise ValueError("A cópia exportada não passou na validação do baralho.")
    return bytes(exported), slot


def suggest_cards(deck, seed, cards, owned):
    proposed = {section: list(deck.get(section, [])) for section in SECTIONS}
    used = deck_cards(proposed)
    references = {card_id for card_id in used if card_id in cards}
    if seed is not None:
        references.add(seed)

    archetypes = Counter()
    related = set()
    for card_id in references:
        card = cards[card_id]
        archetypes.update(card.get("archetypes") or [])
        related.update(card.get("related") or [])

    categories = {kind: [] for kind in TYPE_TARGETS}
    extras = []
    available = {}
    for card_id, count in owned.items():
        card = cards.get(card_id)
        copies = min(count, 3) - used[card_id]
        if not card or copies <= 0 or card.get("type") not in categories:
            continue
        available[card_id] = copies
        kind = card["type"]
        reasons = []
        score = 0
        if seed == card_id:
            score += 100
            reasons.append({"key": "seed", "detail": card["name"]})
        if card_id in related or references.intersection(card.get("related") or []):
            score += 16
            reasons.append({"key": "related", "detail": ""})
        common = sorted(set(card.get("archetypes") or []).intersection(archetypes))
        if common:
            score += min(sum(archetypes[name] for name in common), 5) * 4
            reasons.append({"key": "archetype", "detail": ", ".join(common)})
        level = card.get("level") or 0
        low_monster = kind == "monster" and not card.get("extra") and 1 <= level <= 4
        if low_monster:
            score += 4 + min(card.get("attack") or 0, 2200) / 2200
            reasons.append({"key": "low_level", "detail": str(level)})
        candidate = (score, card_id, card, reasons)
        if card.get("extra"):
            if score:
                extras.append(candidate)
        else:
            categories[kind].append(candidate)

    def ranking(candidate):
        return (-candidate[0], -available[candidate[1]], candidate[2]["name"].casefold(), candidate[1])

    items = {}

    def add(candidate, section, limit, balance=None):
        _, card_id, card, reasons = candidate
        copies = min(available[card_id], limit)
        if copies <= 0:
            return 0
        available[card_id] -= copies
        proposed[section].extend([card_id] * copies)
        key = (section, card_id)
        if key not in items:
            details = [*reasons, {"key": "availability", "detail": str(owned[card_id])}]
            if balance is not None:
                details.append({"key": "balance", "detail": balance})
            items[key] = {"card": card, "copies": 0, "section": section, "reasons": details}
        items[key]["copies"] += copies
        return copies

    def fill(candidates, section, slots, balance=None):
        ranking_order = sorted(candidates, key=ranking)
        # Prefer distinct cards before adding surplus copies with the same role.
        for max_per_card in (2, 1):
            for candidate in ranking_order:
                if slots <= 0:
                    return
                slots -= add(candidate, section, min(slots, max_per_card), balance)

    # When the requested card is owned and fits, make sure it leads the result
    # even when its category would already meet the default composition goal.
    for candidates in categories.values():
        selected = next((candidate for candidate in candidates if candidate[1] == seed), None)
        if selected is not None and (40 - len(proposed["main"])) > 0:
            add(selected, "main", 1)

    current_types = Counter(cards.get(card_id, {}).get("type") for card_id in proposed["main"])
    for kind, desired in TYPE_TARGETS.items():
        fill(categories[kind], "main", min(40 - len(proposed["main"]), desired - current_types[kind]), kind)
    all_main = [candidate for candidates in categories.values() for candidate in candidates]
    fill(all_main, "main", 40 - len(proposed["main"]))
    fill(extras, "extra", min(5, SECTIONS["extra"] - len(proposed["extra"])))
    return {"items": list(items.values()), "deck": proposed}


def quoted_names(card):
    return {(straight or curly).casefold()
            for straight, curly in QUOTED_NAME.findall(card.get("description") or "")}


def related_cards(base, cards, inventory):
    base_id = base["id"]
    base_name = base["name"].casefold()
    named_counts = Counter(card["name"].casefold() for card in cards.values())
    base_mentions = quoted_names(base)
    base_related = set(base.get("related") or ())
    base_archetypes = set(base.get("archetypes") or ())
    connected = inventory["inventory_status"] != "unavailable"
    owned = inventory["owned"]

    def ownership(card_id):
        return owned.get(str(card_id), 0) if connected else None

    items = []
    for card_id, card in cards.items():
        if card_id == base_id:
            continue
        reasons = []
        if card_id in base_related or base_id in (card.get("related") or ()):
            reasons.append({"key": "related", "detail": ""})
        name = card["name"].casefold()
        mentions = []
        if named_counts[name] == 1 and name in base_mentions:
            mentions.append(card["name"])
        if named_counts[base_name] == 1 and base_name in quoted_names(card):
            mentions.append(base["name"])
        if mentions:
            reasons.append({"key": "effect", "detail": ", ".join(mentions)})
        archetypes = sorted(base_archetypes.intersection(card.get("archetypes") or ()), key=str.casefold)
        if archetypes:
            reasons.append({"key": "archetype", "detail": ", ".join(archetypes)})
        if reasons:
            items.append({
                "id": card_id, "name": card["name"], "owned": ownership(card_id),
                "type": card.get("type"), "subtypes": card.get("subtypes") or [],
                "attribute": card.get("attribute"), "extra": bool(card.get("extra")),
                "reason": reasons[0], "reasons": reasons,
            })
    priority = {"related": 0, "effect": 1, "archetype": 2}
    items.sort(key=lambda card: (priority[card["reason"]["key"]], card["name"].casefold(), card["id"]))
    return {"base": {"id": base_id, "name": base["name"], "owned": ownership(base_id)},
            "inventory_status": inventory["inventory_status"], "items": items}


def register_deck_routes(app, monitor, catalog):
    records = Records(monitor)
    app.state.records = records

    def catalog_cards():
        return catalog.cards if catalog is not None else {}

    def require_catalog():
        cards = catalog_cards()
        if not cards:
            raise HTTPException(409, "O catálogo do jogo é necessário para esta operação.")
        return cards

    def checked_deck(body):
        data = body.model_dump(exclude_none=True, exclude=set(IDENTITY_FIELDS))
        try:
            validate_deck(data, catalog_cards())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return data

    def checked_identity(body, *, current=None):
        identity = {}
        for key in IDENTITY_FIELDS:
            if key in body.model_fields_set:
                value = getattr(body, key)
                if value is not None and value != "":
                    identity[key] = value
            elif current is not None and current.get(key) is not None:
                identity[key] = current[key]
        if "avatar_id" in body.model_fields_set and (current is None or body.avatar_id != current.get("avatar_id")):
            validate_avatar(identity.get("avatar_id"))
        return identity

    def gallery_avatar_unlocked(avatar_id):
        if avatar_id is None:
            return False
        gallery = gallery_for_profile(catalog, monitor.data(), monitor.store.profile,
                                      getattr(app.state, "duel_tracker", None))
        return any(item["id"] == avatar_id and item["unlocked"] for item in gallery["items"])

    def validate_avatar(avatar_id):
        if avatar_id is not None and not gallery_avatar_unlocked(avatar_id):
            raise HTTPException(422, {"code": "deck_avatar_locked", "message": "Escolha um avatar liberado na galeria."})

    def game_deck_payload(deck):
        return {**deck, "avatar_id": deck.get("avatar_id") if gallery_avatar_unlocked(deck.get("avatar_id")) else None}

    def checked_list(body):
        cards = list(dict.fromkeys(body.cards))
        if (catalog_items := catalog_cards()) and (unknown := set(cards) - catalog_items.keys()):
            raise HTTPException(422, f"Carta fora do catálogo: {min(unknown)}.")
        return {"name": body.name, "cards": cards}

    @app.get("/api/records")
    def get_records():
        return records.all()

    @app.post("/api/records/decks", status_code=201)
    def create_deck(body: DeckInput):
        with monitor.lock:
            return records.save("decks", {**checked_deck(body), **checked_identity(body)})

    @app.post("/api/records/lists", status_code=201)
    def create_list(body: ListInput):
        return records.save("lists", checked_list(body))

    @app.put("/api/records/decks/{record_id}")
    def update_deck(record_id: int, body: DeckInput):
        with monitor.lock:
            current = records.find("decks", record_id)
            return records.save("decks", {**checked_deck(body), **checked_identity(body, current=current)}, record_id)

    @app.put("/api/records/lists/{record_id}")
    def update_list(record_id: int, body: ListInput):
        return records.save("lists", checked_list(body), record_id)

    @app.delete("/api/records/decks/{record_id}", status_code=204)
    def delete_deck(record_id: int):
        records.delete("decks", record_id)

    @app.delete("/api/records/lists/{record_id}", status_code=204)
    def delete_list(record_id: int):
        records.delete("lists", record_id)

    @app.get("/api/suggestions")
    def suggestions(card_id: int | None = Query(None, gt=0), deck_id: int | None = Query(None, gt=0)):
        with monitor.lock:
            store = monitor.store
            snapshot = monitor.data()
        deck = records.find("decks", deck_id, store=store) if deck_id is not None else {}
        return suggestions_for(deck, card_id, snapshot)

    @app.get("/api/decks/related/{card_id}")
    def base_relationships(card_id: Annotated[int, Field(ge=1, lt=CARD_CAPACITY)]):
        cards = require_catalog()
        if card_id not in cards:
            raise HTTPException(404, "Carta selecionada não encontrada no catálogo.")
        inventory = project_inventory(monitor.data(), catalog)
        return related_cards(cards[card_id], cards, inventory)

    @app.post("/api/suggestions")
    def draft_suggestions(body: SuggestionInput):
        deck = body.deck.model_dump()
        try:
            validate_deck(deck, require_catalog())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return suggestions_for(deck, body.card_id, monitor.data())

    def suggestions_for(deck, card_id, snapshot):
        cards = require_catalog()
        if card_id is not None and card_id not in cards:
            raise HTTPException(404, "Carta selecionada não encontrada no catálogo.")
        inventory = project_inventory(snapshot, catalog)
        if inventory["inventory_status"] == "unavailable":
            raise HTTPException(409, "Conecte um save para ler sua coleção.")
        owned = {int(card_id): copies for card_id, copies in inventory["owned"].items()}
        return suggest_cards(deck, card_id, cards, owned)

    @app.post("/api/ydk/import", status_code=201)
    def import_deck(body: YdkInput):
        try:
            sections = parse_ydk(body.text, require_catalog())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        with monitor.lock:
            return records.save("decks", {"name": body.name, **sections, **checked_identity(body)})

    @app.get("/api/ydk/export/{record_id}")
    def download_ydk(record_id: int):
        deck = records.find("decks", record_id)
        try:
            text = export_ydk(deck, require_catalog())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", deck["name"]).strip(". ") or "baralho"
        filename = quote(f"{name}.ydk", safe="")
        return Response(text, media_type="text/plain", headers={
            "Content-Disposition": f"attachment; filename=baralho.ydk; filename*=UTF-8''{filename}"
        })

    def local_save(request):
        if not getattr(request.state, "is_local", False):
            raise HTTPException(403, "Abra o Companion neste computador para acessar os slots do jogo.")
        with monitor.lock:
            return monitor.store, monitor.save

    def read_game_save(save_path):
        try:
            original, _, version = read_stable(save_path)
        except (OSError, ValueError) as error:
            raise HTTPException(409, "Aguarde até que o save do jogo esteja disponível.") from error
        return original, version

    def identified_slot(original, slot, store):
        summary = slot_summary(original, slot, store.profile)
        if summary["deck"] is not None:
            summary["deck"], = records.game_decks([summary["deck"]], store)
            identity = [summary["deck"].get(key) for key in IDENTITY_FIELDS]
            if any(value is not None for value in identity):
                token = json.dumps([summary["version"], *identity], separators=(",", ":"))
                summary["version"] = sha256(token.encode()).hexdigest()
        return summary

    def identity_values(deck):
        return [(deck or {}).get(key) for key in IDENTITY_FIELDS]

    def check_slot_confirmation(store, save_path, original, slot, confirmation):
        summary = identified_slot(original, slot, store)
        actual = slot_revision(original, slot)
        identity = identity_values(summary["deck"])
        outcome = confirmation.get("outcome")
        if outcome == "confirmed" and actual == confirmation["after"]:
            return summary | confirmation["feedback"] | {"state": "confirmed"}
        if outcome:
            return summary | {"state": "conflict" if outcome == "confirmed" else outcome}

        if actual == confirmation["after"] and identity in (confirmation["prior_identity"],
                                                              identity_values(confirmation["identity"])):
            records.set_game_identity(store, slot, confirmation["identity"],
                                      replaced=confirmation.get("replaced", False))
            summary = identified_slot(original, slot, store) | confirmation["feedback"]
            outcome = "confirmed"
        elif actual != confirmation["before"] or identity != confirmation["prior_identity"]:
            outcome = "conflict"
        else:
            try:
                verify_game_closed()
                stable, _, _ = read_stable(save_path)
                verify_save(stable)
            except (OSError, ValueError, SaveWriteConflict):
                pass
            else:
                if slot_revision(stable, slot) == confirmation["before"]:
                    outcome = "unconfirmed"
        if outcome:
            records.put_slot_confirmation(store, slot, confirmation | {"outcome": outcome})
            log_event("info" if outcome == "confirmed" else "warning", "decks", "slot_write_checked",
                      "Verificação da gravação do baralho concluída.", slot=slot, outcome=outcome)
        return summary | {"state": outcome or "pending"}

    def check_previous_write(store, save_path, original, slot):
        confirmation = records.slot_confirmation(store, slot)
        if confirmation and not confirmation.get("outcome"):
            result = check_slot_confirmation(store, save_path, original, slot, confirmation)
            if result["state"] == "pending":
                raise deck_save_error("slot_pending", "Já existe uma gravação deste slot em verificação.")

    def write_slot(store, save_path, original, updated, version, slot, deck, avatar, source):
        feedback = deck_sync_details(deck, avatar, updated, slot) | {"backup": None}
        identity = {key: deck[key] for key in IDENTITY_FIELDS if key in deck}
        replaced = source != "game" and slot_revision(updated, slot) != slot_revision(original, slot)
        transport = "metadata"
        if updated != original:
            with save_session(save_path, getattr(catalog, "game_dir", None), writable=True,
                              check=verify_game_closed) as session:
                transport = "disk" if session is None else "game_native"
                if session is not None:
                    updated = session.projected(original, updated)
                try:
                    feedback["backup"], _ = apply_game_save(
                        session, save_path, store.path.parent / "save-backups", original, updated,
                        version, (slot_boundaries(slot),),
                    )
                except (SessionError, OSError) as error:
                    if isinstance(error, SessionError):
                        if error.code != "save_uncertain":
                            raise
                        feedback["backup"] = error.backup
                    elif session is not None:
                        raise
                    confirmation = {
                        "token": uuid4().hex,
                        "before": slot_revision(original, slot),
                        "after": slot_revision(updated, slot),
                        "prior_identity": identity_values(identified_slot(original, slot, store)["deck"]),
                        "identity": identity,
                        "feedback": feedback,
                        "replaced": replaced,
                    }
                    records.put_slot_confirmation(store, slot, confirmation)
                    raise deck_save_error("save_uncertain", "Conferindo a gravação do baralho.",
                                          confirmation=confirmation["token"], profile=store.profile, slot=slot) from error
        records.set_game_identity(store, slot, identity, replaced=replaced)
        log_event("info", "decks", "slot_saved", "Baralho salvo no slot do jogo.",
                  source=source, slot=slot, transport=transport, backup_created=bool(feedback["backup"]),
                  card_count=sum(len(deck[key]) for key in SECTIONS))
        return identified_slot(updated, slot, store) | feedback

    def slot_failure(error, slot, source):
        code = error.detail.get("code") if isinstance(error.detail, dict) else None
        level = "info" if code in ("save_uncertain", "waiting_menu", "slot_pending") else "warning"
        log_event(level, "decks", "slot_write_interrupted", "Gravação do baralho interrompida ou em verificação.",
                  source=source, slot=slot, code=code, status=error.status_code)
        return error

    @app.get("/api/save/slots")
    def game_slots(request: Request):
        store, save_path = local_save(request)
        original, version = read_game_save(save_path)
        try:
            names = {deck["slot"]: deck["name"] for deck in checked_save(original)["decks"]}
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return {"items": [{"slot": slot, "name": names.get(slot)} for slot in range(1, SLOT_COUNT + 1)],
                "version": version, "profile": store.profile}

    @app.get("/api/save/slots/{slot}")
    def game_slot(slot: Annotated[int, RoutePath(ge=1, le=SLOT_COUNT)], request: Request):
        store, save_path = local_save(request)
        original, _ = read_game_save(save_path)
        try:
            summary = identified_slot(original, slot, store)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        if summary["deck"] is None:
            raise HTTPException(404, "Este baralho não está mais disponível.")
        return summary

    @app.get("/api/save/slots/{slot}/confirmation/{token}")
    def slot_confirmation(slot: Annotated[int, RoutePath(ge=1, le=SLOT_COUNT)],
                          token: Annotated[str, RoutePath(pattern=r"^[0-9a-f]{32}$")], request: Request):
        store, save_path = local_save(request)
        try:
            with game_save_lock(save_path), monitor.lock:
                if store is not monitor.store or save_path != monitor.save:
                    raise deck_save_error("profile_changed", "O perfil do jogo mudou.")
                confirmation = records.slot_confirmation(store, slot)
                if confirmation is None or confirmation["token"] != token:
                    raise HTTPException(404, "A verificação deste baralho não está disponível.")
                original, _ = read_game_save(save_path)
                return check_slot_confirmation(store, save_path, original, slot, confirmation)
        except (ValueError, SaveWriteConflict) as error:
            raise deck_save_error("save_unavailable", "Aguarde até que o save do jogo esteja disponível.") from error

    @app.put("/api/save/slots/{slot}")
    def edit_game_slot(slot: Annotated[int, RoutePath(ge=1, le=SLOT_COUNT)], body: SlotEdit, request: Request):
        store, save_path = local_save(request)
        try:
            with game_save_lock(save_path), monitor.lock:
                if store is not monitor.store or save_path != monitor.save or body.profile != store.profile:
                    raise deck_save_error("profile_changed", "O perfil do jogo mudou.")
                original, version = read_game_save(save_path)
                check_previous_write(store, save_path, original, slot)
                summary = identified_slot(original, slot, store)
                if summary["deck"] is None or summary["version"] != body.version:
                    raise deck_save_error("slot_changed", "Este baralho mudou no jogo enquanto você editava.", **summary)
                identity = checked_identity(body, current=summary["deck"])
                deck = body.model_dump(exclude=set(IDENTITY_FIELDS)) | identity
                target = game_deck_payload(deck)
                avatar = native_avatar_id(checked_save(original), target["avatar_id"], catalog)
                updated = original
                if any(deck[key] != summary["deck"][key] for key in ("name", *SECTIONS)):
                    updated, _ = export_save_copy(original, target, require_catalog(), slot=slot,
                                                  replace=True, catalog=catalog)
                elif avatar is not None and avatar != summary["deck"]["owner_id"]:
                    updated = write_slot_avatar(original, slot, avatar)
                return write_slot(store, save_path, original, updated, version, slot, deck, avatar, "game")
        except HTTPException as error:
            slot_failure(error, slot, "game")
            raise
        except SessionError as error:
            raise slot_failure(deck_save_error(error.code, str(error)), slot, "game") from error
        except GameRunning as error:
            raise slot_failure(deck_save_error("incompatible", str(error)), slot, "game") from error
        except SaveWriteConflict as error:
            raise slot_failure(deck_save_error("waiting_menu", str(error)), slot, "game") from error
        except OSError as error:
            raise slot_failure(deck_save_error("save_uncertain", "O jogo ainda não confirmou a gravação."),
                               slot, "game") from error
        except ValueError as error:
            raise slot_failure(HTTPException(422, str(error)), slot, "game") from error

    @app.get("/api/save/export/{record_id}")
    def download_save(record_id: int, request: Request, slot: int | None = Query(None, ge=1, le=SLOT_COUNT),
                      replace: bool = False):
        store, save_path = local_save(request)
        deck = records.find("decks", record_id, store=store)
        original, _ = read_game_save(save_path)
        try:
            target = game_deck_payload(deck)
            data, slot = export_save_copy(original, target, require_catalog(),
                                          slot=slot if slot is not None else deck.get("game_slot"),
                                          replace=replace, catalog=catalog)
            details = deck_sync_details(deck, native_avatar_id(checked_save(original), target["avatar_id"], catalog), data, slot)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return Response(data, media_type="application/octet-stream", headers={
            "Content-Disposition": "attachment; filename=savegame.dat",
            "X-Deck-Slot": str(slot),
            "X-Deck-Avatar-Sync": details["avatar_sync"],
            "X-Deck-Name-Truncated": "1" if details["name_truncated"] else "0",
        })

    def apply_to_slot(body, request, resolve_deck, *, source, expected_profile=None):
        store, save_path = local_save(request)
        cards = require_catalog()
        try:
            with game_save_lock(save_path), monitor.lock:
                if (store is not monitor.store or save_path != monitor.save
                        or expected_profile is not None and expected_profile != store.profile):
                    raise deck_save_error("profile_changed", "O perfil do save mudou. Confira o slot novamente.")
                original, version = read_game_save(save_path)
                if version != body.version:
                    raise SaveWriteConflict("O save mudou desde que você abriu a seleção. Confira o slot novamente.")
                snapshot = checked_save(original)
                deck, target = resolve_deck(store, snapshot)
                avatar = native_avatar_id(snapshot, target.get("avatar_id"), catalog)
                check_previous_write(store, save_path, original, body.slot)
                updated, slot = export_save_copy(original, target, cards, slot=body.slot,
                                                 replace=body.replace, catalog=catalog)
                return write_slot(store, save_path, original, updated, version, slot, deck, avatar, source)
        except HTTPException as error:
            slot_failure(error, body.slot, source)
            raise
        except SessionError as error:
            raise slot_failure(deck_save_error(error.code, str(error)), body.slot, source) from error
        except GameRunning as error:
            raise slot_failure(deck_save_error("incompatible", str(error)), body.slot, source) from error
        except SaveWriteConflict as error:
            raise slot_failure(HTTPException(409, str(error)), body.slot, source) from error
        except OSError as error:
            raise slot_failure(deck_save_error("save_uncertain", "O jogo ainda não confirmou a gravação."),
                               body.slot, source) from error
        except ValueError as error:
            raise slot_failure(HTTPException(422, str(error)), body.slot, source) from error

    @app.post("/api/save/apply/{record_id}")
    def apply_deck(record_id: int, body: SaveApplyInput, request: Request):
        def resolve(store, _snapshot):
            deck = records.find("decks", record_id, store=store)
            return deck, game_deck_payload(deck)

        return apply_to_slot(body, request, resolve, source="companion")

    @app.post("/api/save/apply/character/{character_id}/{deck_id}")
    def apply_character_deck(character_id: Annotated[int, RoutePath(ge=0)],
                             deck_id: Annotated[int, RoutePath(ge=0)],
                             body: CharacterSaveApplyInput, request: Request):
        def resolve(store, snapshot):
            tracker = getattr(app.state, "duel_tracker", None)
            wins = tracker.gallery_win_ids(store.profile) if tracker is not None else ()
            character = gallery_detail(catalog, snapshot, character_id, wins)
            options = character["decks"] if character else ()
            source = next((deck for deck in options if deck["id"] == deck_id
                           and deck["status"] == "available"), None)
            if source is None:
                raise HTTPException(404, "Este baralho não está disponível na Galeria.")
            deck = {"name": source["name"], "owner_name": character["name"], "avatar_id": character_id,
                    **{section: list(source[section]) for section in SECTIONS}}
            return deck, deck

        return apply_to_slot(body, request, resolve, source="gallery", expected_profile=body.profile)
