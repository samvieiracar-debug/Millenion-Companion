from binascii import crc32
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import Monitor, create_app
from decks import DECK_OFFSET, SLOT_SIZE, export_save_copy, register_deck_routes, save_crc
from game_data import Catalog
from save_reader import CARD_OFFSET, parse_save
from save_slots import SaveWriteConflict
from test_backend import fixture
from test_duelist_gallery import gallery_catalog


def card(card_id, **details):
    return {
        "id": card_id,
        "name": f"Card {card_id}",
        "passcode": card_id,
        "type": "monster",
        "level": 4,
        "extra": False,
        **details,
    }


def signed_save():
    data = fixture(cards={card_id: 3 for card_id in range(4007, 4050)})
    struct.pack_into("<I", data, 12, save_crc(data))
    return bytes(data)


class DeckTests(unittest.TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.path = Path(storage.name)
        self.save = self.path / "savegame.dat"
        self.original = signed_save()
        self.save.write_bytes(self.original)
        self.cards = {card_id: card(card_id) for card_id in range(4007, 4050)}
        self.cards[4007].update(archetypes=["Series"])
        self.cards[4008].update(archetypes=["Series"])
        self.cards[4048].update(related=[4007], extra=True)

    def client(self, monitor, *, local=True):
        app = FastAPI()
        if local:
            @app.middleware("http")
            async def host(request, call_next):
                request.state.is_local = True
                return await call_next(request)
        register_deck_routes(app, monitor, SimpleNamespace(cards=self.cards))
        return TestClient(app)

    def test_ydk_round_trip_and_missing_code(self):
        monitor = Monitor(self.save, self.path / "test.db")
        with self.client(monitor) as client:
            text = "#created by Test\n#main\n00004007\n#extra\n00004048\n!side\n00004008\n"
            imported = client.post("/api/ydk/import", json={"name": "Importado", "text": text})
            self.assertEqual(imported.status_code, 201)
            item = imported.json()
            self.assertEqual([(section, item[section]) for section in ("main", "extra", "side")],
                             [("main", [4007]), ("extra", [4048]), ("side", [4008])])
            exported = client.get(f"/api/ydk/export/{item['id']}")
            self.assertEqual(exported.text, text.replace("by Test", "by Millennium Companion"))
            self.assertEqual(client.post("/api/ydk/import", json={
                "name": "Desconhecido",
                "text": "#main\n12345678\n",
            }).status_code, 422)

    def test_suggestions_only_owned_copies_with_explanations(self):
        monitor = Monitor(self.save, self.path / "test.db")
        monitor.tick()
        with self.client(monitor) as client:
            reply = client.get("/api/suggestions?card_id=4007").json()
        self.assertEqual(len(reply["deck"]["main"]), 40)
        self.assertEqual(reply["deck"]["main"][0], 4007)
        self.assertEqual(reply["deck"]["extra"], [4048, 4048, 4048])
        self.assertTrue(all(item["copies"] <= 3 for item in reply["items"]))
        self.assertIn("seed", [reason["key"] for reason in reply["items"][0]["reasons"]])

    def test_card_relationships_include_missing_cards_and_specific_reasons(self):
        self.cards[4007].update(related=[4049], description='Add "Card 4050" from your Deck.')
        self.cards[4050] = card(4050)
        self.cards[4051] = card(4051, description="If you control “Card 4007”, draw 1 card.")
        self.cards[4052] = card(4052, description="A generic Card 4007 mention.")
        monitor = Monitor(self.save, self.path / "test.db")
        monitor.tick()
        with self.client(monitor) as client:
            result = client.get("/api/decks/related/4007").json()
            self.assertEqual(result["base"], {"id": 4007, "name": "Card 4007", "owned": 3})
            self.assertEqual([item["id"] for item in result["items"]], [4048, 4049, 4050, 4051, 4008])
            self.assertEqual([item["reason"]["key"] for item in result["items"]],
                             ["related", "related", "effect", "effect", "archetype"])
            self.assertEqual([item["reason"]["detail"] for item in result["items"][2:]],
                             ["Card 4050", "Card 4007", "Series"])
            self.assertEqual([item["owned"] for item in result["items"][2:4]], [0, 0])
            self.assertEqual(client.get("/api/decks/related/4999").status_code, 404)
        self.assertEqual(self.save.read_bytes(), self.original)
        self.assertEqual(monitor.store.events(), [])

    def test_card_relationships_remain_available_without_save(self):
        monitor = Monitor(self.path / "unavailable.dat", self.path / "test.db")
        with self.client(monitor) as client:
            result = client.get("/api/decks/related/4007").json()
            self.assertEqual(result["inventory_status"], "unavailable")
            self.assertIsNone(result["base"]["owned"])
            self.assertEqual([item["id"] for item in result["items"]], [4048, 4008])
            self.assertTrue(all(item["owned"] is None for item in result["items"]))

    def test_records_are_persisted_and_profile_scoped(self):
        db = self.path / "test.db"
        monitor = Monitor(self.save, db)
        with self.client(monitor) as client:
            reply = client.post("/api/records/lists", json={"name": "Favoritos", "cards": [4007, 4007]}).json()
            list_id = reply["id"]
            self.assertEqual(reply["cards"], [4007])
            updated = client.put(f"/api/records/lists/{list_id}", json={"name": "Desejos", "cards": [4008]})
            self.assertEqual(updated.json()["cards"], [4008])
        other_profile = Monitor(self.path / "other-save.dat", db)
        with self.client(other_profile) as client:
            self.assertEqual(client.get("/api/records").json()["lists"], [])
            self.assertEqual(client.delete(f"/api/records/lists/{list_id}").status_code, 404)
        with self.client(Monitor(self.save, db)) as client:
            self.assertEqual(client.get("/api/records").json()["lists"][0]["name"], "Desejos")
            self.assertEqual(client.delete(f"/api/records/lists/{list_id}").status_code, 204)

    def test_deck_avatars_follow_gallery_unlocks_for_the_active_profile(self):
        saved = bytearray(self.original)
        struct.pack_into("<i", saved, 0x1010 + 91 * 4, 3)
        struct.pack_into("<I", saved, 12, save_crc(saved))
        self.save.write_bytes(saved)
        db = self.path / "test.db"
        monitor = Monitor(self.save, db)
        catalog = gallery_catalog()
        catalog.cards = self.cards
        app = create_app(monitor, catalog)
        with TestClient(app, base_url="http://127.0.0.1:8767", client=("127.0.0.1", 50000)) as client:
            tracker = app.state.duel_tracker
            with patch.object(tracker, "gallery_win_ids", side_effect=lambda profile: {42} if profile == monitor.store.profile else set()):
                items = client.get("/api/gallery").json()["items"]
                self.assertEqual([item["id"] for item in items if item["unlocked"]], [17, 42])
                fields = {"name": "Catálogo", "owner_name": "  Lívia  ", "avatar_id": 42, "main": [4007]}
                created = client.post("/api/records/decks", json=fields)
                self.assertEqual(created.status_code, 201, created.text)
                deck = created.json()
                self.assertEqual(deck["owner_name"], "Lívia")
                self.assertEqual(deck["avatar_id"], 42)
                self.assertEqual(client.get("/api/records").json()["decks"], [deck])
                for avatar_id in (63, 999):
                    rejected = client.post("/api/records/decks", json={**fields, "avatar_id": avatar_id})
                    self.assertEqual(rejected.json()["detail"]["code"], "deck_avatar_locked")
                imported = client.post("/api/ydk/import", json={
                    "name": "Importado", "text": "#main\n00004007\n", "owner_name": "Lívia", "avatar_id": 17,
                })
                self.assertEqual(imported.status_code, 201, imported.text)
                self.assertEqual(imported.json()["avatar_id"], 17)
                self.assertEqual(client.get(f"/api/ydk/export/{imported.json()['id']}").text,
                                 "#created by Millennium Companion\n#main\n00004007\n#extra\n!side\n")
            self.assertFalse(next(item for item in client.get("/api/gallery").json()["items"] if item["id"] == 42)["unlocked"])
            route = f"/api/records/decks/{deck['id']}"
            updated = client.put(route, json={**fields, "owner_name": "Nina"})
            self.assertEqual(updated.status_code, 200, updated.text)
            self.assertEqual(updated.json()["avatar_id"], 42)
            legacy_update = client.put(route, json={"name": "Editado", "main": [4007]})
            self.assertEqual(legacy_update.json()["owner_name"], "Nina")
            self.assertEqual(legacy_update.json()["avatar_id"], 42)
            cleared = client.put(route, json={**fields, "owner_name": "", "avatar_id": None})
            self.assertNotIn("owner_name", cleared.json())
            self.assertNotIn("avatar_id", cleared.json())
        other = create_app(Monitor(self.path / "outro.dat", db), catalog)
        with TestClient(other, base_url="http://127.0.0.1:8767", client=("127.0.0.1", 50000)) as client:
            self.assertEqual(client.get("/api/records").json()["decks"], [])
            self.assertEqual(client.post("/api/records/decks", json={**fields, "avatar_id": 17}).status_code, 422)

    def test_game_identity_changes_without_writing_save_and_rejects_stale_edits(self):
        fields = {"name": "Principal", "main": list(range(4007, 4047)), "extra": [], "side": []}
        original, _ = export_save_copy(self.original, fields, self.cards, slot=17)
        original, _ = export_save_copy(original, {**fields, "name": "Vizinho"}, self.cards, slot=18)
        self.save.write_bytes(original)
        db = self.path / "test.db"
        catalog = gallery_catalog()
        catalog.cards = self.cards
        app = create_app(Monitor(self.save, db), catalog)
        with TestClient(app, base_url="http://127.0.0.1:8767", client=("127.0.0.1", 50000)) as client:
            route = "/api/save/slots/17"
            slot = client.get(route).json()
            before = client.get("/api/state").json()
            edit = {**fields, "profile": slot["profile"], "version": slot["version"], "owner_name": "Álvaro", "avatar_id": 42}
            self.assertEqual(client.put(route, json=edit).json()["detail"]["code"], "deck_avatar_locked")
            with patch.object(app.state.duel_tracker, "gallery_win_ids", return_value={42}), patch("decks.save_session") as session:
                updated = client.put(route, json=edit)
                self.assertEqual(updated.status_code, 200, updated.text)
                self.assertIsNone(updated.json()["backup"])
                self.assertEqual(updated.json()["avatar_sync"], "companion")
                self.assertNotEqual(updated.json()["version"], slot["version"])
                self.assertEqual(client.put(route, json=edit).json()["detail"]["code"], "slot_changed")
                state = client.get("/api/state").json()
                self.assertEqual(state["snapshot_id"], before["snapshot_id"])
                self.assertGreater(state["deck_revision"], before["deck_revision"])
                self.assertEqual(state["data"]["decks"][0]["owner_name"], "Álvaro")
                self.assertEqual(client.get("/api/decks").json()[0]["avatar_id"], 42)
                self.assertNotIn("owner_name", client.get("/api/save/slots/18").json()["deck"])
                local = client.post("/api/records/decks", json={**fields, "owner_name": "Flávia", "avatar_id": 42}).json()
                slots = client.get("/api/save/slots").json()
                copied = client.post(f"/api/save/apply/{local['id']}", json={
                    "slot": 17, "version": slots["version"], "replace": True,
                })
                self.assertEqual(copied.status_code, 200, copied.text)
                self.assertIsNone(copied.json()["backup"])
                self.assertEqual(copied.json()["avatar_sync"], "companion")
                session.assert_not_called()
        self.assertEqual(self.save.read_bytes(), original)
        self.assertFalse((self.path / "save-backups").exists())
        restarted = create_app(Monitor(self.save, db), catalog)
        with TestClient(restarted, base_url="http://127.0.0.1:8767", client=("127.0.0.1", 50000)) as client:
            self.assertEqual(client.get(route).json()["deck"]["owner_name"], "Flávia")
            self.assertEqual(client.get(route).json()["deck"]["avatar_id"], 42)

    def test_native_avatar_export_validates_catalog_and_high_unlock_bits(self):
        original = bytearray(self.original)
        for avatar in (17, 174, 192):
            original[0xFF0 + avatar // 8] |= 1 << (avatar % 8)
        struct.pack_into("<I", original, 12, save_crc(original))
        self.assertEqual(parse_save(original)["unlocks"]["avatars"], [17, 174])
        catalog = SimpleNamespace(characters={17: {}, 42: {}, 174: {}, 192: {}})
        deck = {"name": "Novo", "main": list(range(4007, 4047)), "extra": [], "side": [], "avatar_id": 174}
        exported, _ = export_save_copy(original, deck, self.cards, slot=3, catalog=catalog)
        self.assertEqual(parse_save(exported)["decks"][0]["owner_id"], 174)
        for avatar in (None, 42, 192):
            same, _ = export_save_copy(exported, {**deck, "avatar_id": avatar}, self.cards,
                                       slot=3, replace=True, catalog=catalog)
            self.assertEqual(same, exported)

    def test_game_native_avatar_writes_only_slot_owner_and_reports_long_title(self):
        original = bytearray(self.original)
        for avatar in (17, 42):
            original[0xFF0 + avatar // 8] |= 1 << (avatar % 8)
        struct.pack_into("<I", original, 12, save_crc(original))
        fields = {"name": "Inicial", "main": list(range(4007, 4047)), "extra": [], "side": []}
        first, _ = export_save_copy(original, fields, self.cards, slot=17)
        before = bytearray(first)
        offset = DECK_OFFSET + 16 * SLOT_SIZE
        before[offset + 0x124] = 3
        before[offset + 0x48 + 80] = 2  # Unused card storage must survive avatar-only edits.
        struct.pack_into("<I", before, 12, save_crc(before))
        self.save.write_bytes(before)
        catalog = gallery_catalog()
        catalog.cards = self.cards
        app = create_app(Monitor(self.save, self.path / "test.db"), catalog)
        with TestClient(app, base_url="http://127.0.0.1:8767", client=("127.0.0.1", 50000)) as client:
            with patch.object(app.state.duel_tracker, "gallery_win_ids", return_value={17, 42}), \
                    patch("decks.verify_game_closed"), patch("save_slots.verify_game_closed"):
                slot = client.get("/api/save/slots/17").json()
                answer = client.put("/api/save/slots/17", json={**fields, "profile": slot["profile"],
                                    "version": slot["version"], "owner_name": "Dona", "avatar_id": 42})
                self.assertEqual(answer.status_code, 200, answer.text)
                self.assertEqual((answer.json()["avatar_sync"], answer.json()["deck"]["owner_id"]), ("game", 42))
                self.assertFalse(answer.json()["name_truncated"])
                expected = bytearray(before)
                struct.pack_into("<H", expected, offset + 0x120, 42)
                struct.pack_into("<I", expected, 12, save_crc(expected))
                self.assertEqual(self.save.read_bytes(), expected)
                self.assertEqual(answer.json()["deck"]["owner_name"], "Dona")

                saved = client.post("/api/records/decks", json={**fields, "name": "A" * 30 + "🎴!",
                                     "avatar_id": 17, "owner_name": "Outro dono"}).json()
                copy = client.get(f"/api/save/export/{saved['id']}?slot=17&replace=true")
                self.assertEqual(copy.headers["X-Deck-Name-Truncated"], "1")
                self.assertEqual(copy.headers["X-Deck-Avatar-Sync"], "game")
                self.assertEqual(parse_save(copy.content)["decks"][0]["owner_id"], 17)
                self.assertEqual(parse_save(copy.content)["decks"][0]["name"], "A" * 30)
                self.assertEqual(self.save.read_bytes(), expected)
                version = client.get("/api/save/slots").json()["version"]
                applied = client.post(f"/api/save/apply/{saved['id']}", json={"slot": 17, "version": version, "replace": True})
                self.assertEqual(applied.status_code, 200, applied.text)
                self.assertEqual((applied.json()["avatar_sync"], applied.json()["name_truncated"]), ("game", True))
                self.assertEqual(self.save.read_bytes(), copy.content)

    def test_routes_follow_a_save_discovered_after_startup(self):
        db = self.path / "test.db"
        monitor = Monitor(self.path / "waiting.dat", db)
        discovered = Monitor(self.save, db)
        discovered.tick()
        with self.client(monitor) as client:
            old = client.post("/api/records/lists", json={"name": "Outro perfil", "cards": [4007]}).json()
            with monitor.lock:
                monitor.store = discovered.store
                monitor.save = discovered.save
                monitor.last = discovered.last
            self.assertEqual(client.get("/api/records").json()["lists"], [])
            new = client.post("/api/records/lists", json={"name": "Seu save", "cards": [4008]}).json()
            self.assertEqual(client.get("/api/records").json()["lists"], [new])
            self.assertEqual(client.delete(f"/api/records/lists/{old['id']}").status_code, 404)

    def test_copy_preserves_original_and_validates_availability(self):
        monitor = Monitor(self.save, self.path / "test.db")
        body = {"name": "Baralho de teste", "main": list(range(4007, 4047)), "extra": [4048], "side": [4049]}
        with self.client(monitor) as client:
            deck = client.post("/api/records/decks", json=body).json()
            result = client.get(f"/api/save/export/{deck['id']}")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.headers["X-Deck-Slot"], "1")
        self.assertEqual(self.save.read_bytes(), self.original)
        self.assertEqual(result.content[16:DECK_OFFSET], self.original[16:DECK_OFFSET])
        self.assertEqual(result.content[DECK_OFFSET + SLOT_SIZE:], self.original[DECK_OFFSET + SLOT_SIZE:])
        self.assertEqual(save_crc(result.content), struct.unpack_from("<I", result.content, 12)[0])
        saved_deck = parse_save(result.content)["decks"][0]
        for section in ("main", "extra", "side"):
            self.assertEqual(saved_deck[section], body[section])
        invalid_signature = self.original[:12] + bytes(4) + self.original[16:]
        with self.assertRaisesRegex(ValueError, "assinatura"):
            export_save_copy(invalid_signature, body, self.cards)
        with self.client(monitor, local=False) as client:
            self.assertEqual(client.get(f"/api/save/export/{deck['id']}").status_code, 403)

    def test_export_targets_the_saved_slot_and_preserves_the_original(self):
        monitor = Monitor(self.save, self.path / "test.db")
        body = {"name": "Posição escolhida", "main": list(range(4007, 4047)), "game_slot": 32}
        with self.client(monitor) as client:
            deck = client.post("/api/records/decks", json=body).json()
            self.assertEqual(client.get("/api/records").json()["decks"][0]["game_slot"], 32)
            self.assertEqual(client.post("/api/records/decks", json={**body, "game_slot": 33}).status_code, 422)
            result = client.get(f"/api/save/export/{deck['id']}")
            self.assertEqual(result.headers["X-Deck-Slot"], "32")
            self.assertEqual(parse_save(result.content)["decks"][0]["slot"], 32)
            override = client.get(f"/api/save/export/{deck['id']}?slot=7")
            self.assertEqual(override.headers["X-Deck-Slot"], "7")
        self.assertEqual(self.save.read_bytes(), self.original)

    def test_apply_checks_the_slot_and_version_and_keeps_a_backup(self):
        old = {"name": "Antigo", "main": list(range(4007, 4047)), "extra": [], "side": []}
        occupied, _ = export_save_copy(self.original, old, self.cards, slot=9)
        self.save.write_bytes(occupied)
        monitor = Monitor(self.save, self.path / "test.db")
        with self.client(monitor) as client:
            slots = client.get("/api/save/slots").json()
            self.assertEqual(len(slots["items"]), 32)
            self.assertEqual(slots["items"][8], {"slot": 9, "name": "Antigo"})
            self.assertEqual(slots["items"][9], {"slot": 10, "name": None})
            deck = client.post("/api/records/decks", json={**old, "name": "Novo"}).json()
            url = f"/api/save/apply/{deck['id']}"
            args = {"slot": 9, "version": slots["version"]}
            self.assertEqual(client.post(url, json=args).status_code, 422)
            with patch("decks.verify_game_closed", side_effect=SaveWriteConflict("Jogo aberto")):
                failed = client.post(url, json={**args, "replace": True})
            self.assertEqual(failed.status_code, 409)
            self.assertEqual(self.save.read_bytes(), occupied)
            with patch("decks.verify_game_closed"), patch("save_slots.verify_game_closed"):
                result = client.post(url, json={**args, "replace": True})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(client.post(url, json={**args, "replace": True}).status_code, 409)
            info = result.json()
            self.assertEqual(info["slot"], 9)
            self.assertEqual((self.path / "save-backups" / info["backup"]).read_bytes(), occupied)
            updated = self.save.read_bytes()
            self.assertEqual(parse_save(updated)["decks"][0]["name"], "Novo")
            self.assertEqual(struct.unpack_from("<I", updated, 12)[0], save_crc(updated))
        with self.client(monitor, local=False) as client:
            self.assertEqual(client.get("/api/save/slots").status_code, 403)
            self.assertEqual(client.post(url, json={**args, "replace": True}).status_code, 403)

    def character_deck_fixture(self):
        catalog = gallery_catalog()
        catalog.cards = self.cards
        deck = catalog.duelist_decks[52]
        deck.update(main=tuple(range(4007, 4047)), extra=(4048,), side=(4049,))
        unlocked = bytearray(self.original)
        episode = 0x1B78 + 5 * 1208 + 8 + 2 * 24
        struct.pack_into("<3i", unlocked, episode, 3, 0, 200)
        unlocked[0xFF0 + 42 // 8] |= 1 << (42 % 8)
        struct.pack_into("<I", unlocked, 12, save_crc(unlocked))
        return catalog, deck, bytes(unlocked)

    def test_copies_the_character_deck_into_the_selected_slot_only(self):
        catalog, source, unlocked = self.character_deck_fixture()
        deck = {section: list(source[section]) for section in ("main", "extra", "side")}
        original, _ = export_save_copy(unlocked, {**deck, "name": "Vizinho"}, self.cards, slot=18)
        self.save.write_bytes(original)
        monitor = Monitor(self.save, self.path / "test.db")
        with TestClient(create_app(monitor, catalog), base_url="http://127.0.0.1:8768",
                        client=("127.0.0.1", 50000)) as client:
            slots = client.get("/api/save/slots").json()
            body = {"slot": 17, "profile": slots["profile"], "version": slots["version"]}
            url = "/api/save/apply/character/42/52"
            self.assertEqual(client.post(url, json={**body, "profile": "outro"}).json()["detail"]["code"],
                             "profile_changed")
            self.assertEqual(client.post("/api/save/apply/character/17/51", json=body).status_code, 404)
            self.assertEqual(client.post("/api/save/apply/character/42/51", json=body).status_code, 404)
            self.assertEqual(client.post(url, json={**body, "slot": 18}).status_code, 422)
            self.assertEqual(self.save.read_bytes(), original)
            with patch("decks.verify_game_closed"), patch("save_slots.verify_game_closed"):
                written = client.post(url, json=body)
            self.assertEqual(written.status_code, 200, written.text)
            result = written.json()
            self.assertEqual((result["slot"], result["avatar_sync"]), (17, "game"))
            self.assertEqual(result["deck"]["name"], source["name"])
            self.assertEqual((result["deck"]["owner_name"], result["deck"]["owner_id"]), ("Duelista", 42))
            self.assertEqual({section: result["deck"][section] for section in deck}, deck)
            self.assertEqual(client.get("/api/records").json()["decks"], [])
            self.assertEqual((self.path / "save-backups" / result["backup"]).read_bytes(), original)
        changed = self.save.read_bytes()
        begin = DECK_OFFSET + 16 * SLOT_SIZE
        self.assertEqual((changed[:12], changed[16:begin], changed[begin + SLOT_SIZE:]),
                         (original[:12], original[16:begin], original[begin + SLOT_SIZE:]))

    def test_copy_reports_cards_missing_from_the_collection(self):
        catalog, _, unlocked = self.character_deck_fixture()
        original = bytearray(unlocked)
        original[CARD_OFFSET + 4049] &= ~7
        struct.pack_into("<I", original, 12, save_crc(original))
        self.save.write_bytes(original)
        monitor = Monitor(self.save, self.path / "test.db")
        with TestClient(create_app(monitor, catalog), base_url="http://127.0.0.1:8768",
                        client=("127.0.0.1", 50000)) as client:
            slots = client.get("/api/save/slots").json()
            response = client.post("/api/save/apply/character/42/52",
                                   json={"slot": 1, "profile": slots["profile"], "version": slots["version"]})
            self.assertEqual(response.status_code, 422, response.text)
            self.assertIn("Card 4049", response.json()["detail"])
        self.assertEqual(self.save.read_bytes(), original)
        self.assertFalse((self.path / "save-backups").exists())

    def test_concurrent_change_before_replacement_preserves_the_changed_save(self):
        monitor = Monitor(self.save, self.path / "test.db")
        with self.client(monitor) as client:
            slots = client.get("/api/save/slots").json()
            deck = client.post("/api/records/decks", json={
                "name": "Baralho", "main": list(range(4007, 4047)),
            }).json()
            other = {**deck, "name": "Gravação externa"}
            changed, _ = export_save_copy(self.original, other, self.cards, slot=12)
            with patch("decks.verify_game_closed"), patch(
                "save_slots.verify_game_closed", side_effect=lambda: self.save.write_bytes(changed)
            ):
                result = client.post(f"/api/save/apply/{deck['id']}", json={
                    "slot": 1, "version": slots["version"],
                })
            self.assertEqual(result.status_code, 409)
        self.assertEqual(self.save.read_bytes(), changed)
        self.assertEqual(list((self.path / "save-backups").iterdir()), [])
        self.assertEqual(list(self.path.glob("*.tmp")), [])

    def test_confirmed_write_changes_only_the_selected_slot_and_save_crc(self):
        main = list(range(4007, 4047))
        old_deck = {"name": "Anterior", "main": main, "extra": [], "side": []}
        original, _ = export_save_copy(self.original, old_deck, self.cards, slot=17)
        original, _ = export_save_copy(original, {**old_deck, "name": "Vizinho"}, self.cards, slot=18)
        self.save.write_bytes(original)
        edited = {"name": "Edição do montador", "main": main[1:] + [4047], "extra": [4048], "side": [4049], "game_slot": 17}
        catalog = Catalog()
        catalog.cards = self.cards
        monitor = Monitor(self.save, self.path / "test.db")
        with TestClient(create_app(monitor, catalog), base_url="http://127.0.0.1:8767",
                        client=("127.0.0.1", 50000)) as client:
            saved = client.post("/api/records/decks", json=edited)
            self.assertEqual(saved.status_code, 201)
            self.assertEqual(saved.json()["game_slot"], 17)
            slots = client.get("/api/save/slots")
            self.assertEqual(slots.status_code, 200)
            self.assertEqual(slots.json()["items"][16], {"slot": 17, "name": "Anterior"})
            url = f"/api/save/apply/{saved.json()['id']}"
            intent = {"slot": 17, "version": slots.json()["version"]}
            self.assertEqual(client.post(url, json=intent).status_code, 422)
            self.assertEqual(self.save.read_bytes(), original)
            self.assertFalse((self.path / "save-backups").exists())
            with patch("decks.verify_game_closed") as preflight, patch("save_slots.verify_game_closed") as before_swap:
                written = client.post(url, json={**intent, "replace": True})
                self.assertEqual(written.status_code, 200)
                preflight.assert_called_once_with()
                before_swap.assert_called_once_with()
            self.assertEqual(client.get("/api/save/slots").json()["items"][16], {"slot": 17, "name": edited["name"]})

        updated = self.save.read_bytes()
        offset = DECK_OFFSET + 16 * SLOT_SIZE
        self.assertEqual(len(updated), len(original))
        self.assertEqual(updated[:12], original[:12])
        self.assertEqual(updated[16:offset], original[16:offset])
        self.assertEqual(updated[offset + SLOT_SIZE:], original[offset + SLOT_SIZE:])
        self.assertNotEqual(updated[offset:offset + SLOT_SIZE], original[offset:offset + SLOT_SIZE])
        self.assertEqual(struct.unpack_from("<I", updated, 12)[0],
                         crc32(updated[:12] + bytes(4) + updated[16:]) ^ 0xFFFFFFFF)
        self.assertEqual(written.json()["slot"], 17)
        backup = self.path / "save-backups" / written.json()["backup"]
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(list(backup.parent.iterdir()), [backup])
        self.assertEqual(list(self.path.glob("*.tmp")), [])
        target, neighbor = parse_save(updated)["decks"]
        self.assertEqual((target["slot"], target["name"]), (17, edited["name"]))
        self.assertEqual((neighbor["slot"], neighbor["name"]), (18, "Vizinho"))
        for section in ("main", "extra", "side"):
            self.assertEqual(target[section], edited[section])


if __name__ == "__main__":
    unittest.main()
