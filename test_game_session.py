from contextlib import nullcontext
from ctypes import addressof, create_string_buffer
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import Monitor, create_app
from decks import export_save_copy, slot_boundaries
from game_data import Catalog
from game_session import CAMPAIGN_DUEL_SELECTION, CAMPAIGN_SERIES, LiveSave, MAIN_MENU, SessionError, process_memory
from save_reader import CARD_OFFSET, parse_save, read_stable, save_crc
from save_slots import GameRunning, apply_game_save
from tests_decks import card, signed_save


class SaveEngine(LiveSave):
    DATA = 0x20000
    FLAGS = 0x40000

    def __init__(self, save):
        super().__init__(0, self.read_bytes, self.write_bytes)
        self.save = save
        self.screen = MAIN_MENU
        self.memory = bytearray(save.read_bytes())
        self.writes = []
        self.advance_counter = False
        self.publish = True

    def screen_state(self):
        return self.screen

    def addresses(self):
        return self.DATA, self.FLAGS

    def read_bytes(self, address, size):
        offset = address - self.DATA
        return bytes(self.memory[offset:offset + size])

    def write_bytes(self, address, data):
        self.writes.append((address, data))
        if address == self.FLAGS + 92:
            if self.advance_counter:
                counter, = struct.unpack_from("<I", self.memory, 16)
                struct.pack_into("<I", self.memory, 16, counter + 1)
            struct.pack_into("<I", self.memory, 12, save_crc(self.memory))
            if self.publish:
                self.save.write_bytes(self.memory)
        elif address < self.FLAGS:
            offset = address - self.DATA
            self.memory[offset:offset + len(data)] = data


class NativeSaveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.save = self.directory / "savegame.dat"
        self.cards = {identity: card(identity) for identity in range(4007, 4050)}
        self.deck = {"name": "Principal", "main": list(range(4007, 4047)), "extra": [], "side": []}
        original, _ = export_save_copy(signed_save(), self.deck, self.cards, slot=4)
        self.original, _ = export_save_copy(original, {**self.deck, "name": "Vizinho"}, self.cards, slot=5)
        self.updated, _ = export_save_copy(self.original, {**self.deck, "name": "Alterado"}, self.cards,
                                           slot=4, replace=True)
        self.save.write_bytes(self.original)
        _, _, self.version = read_stable(self.save)
        self.backups = self.directory / "save-backups"
        self.engine = SaveEngine(self.save)

    def test_updates_only_requested_bytes_and_confirms_native_publish(self):
        start, end = slot_boundaries(4)
        struct.pack_into("<I", self.engine.memory, 16, 82)
        struct.pack_into("<I", self.engine.memory, 0x1B74, 17)
        projected = self.engine.projected(self.original, self.updated)
        backup, version = apply_game_save(self.engine, self.save, self.backups, self.original,
                                         projected, self.version, [(start, end)])
        self.assertEqual(self.save.read_bytes(), projected)
        self.assertEqual(read_stable(self.save)[2], version)
        self.assertEqual((self.backups / backup).read_bytes(), self.original)
        self.assertEqual(projected[end:], self.original[end:])
        self.assertEqual(struct.unpack_from("<I", projected, 16)[0], 82)
        self.assertEqual(struct.unpack_from("<I", projected, 0x1B74)[0], 17)
        self.assertEqual(self.engine.writes[-3:], [(SaveEngine.FLAGS + 88, bytes(1)),
                                                   (SaveEngine.FLAGS + 112, struct.pack("<i", 2)),
                                                   (SaveEngine.FLAGS + 92, struct.pack("<i", 1))])
        for address, payload in self.engine.writes[:-3]:
            self.assertLessEqual(start, address - SaveEngine.DATA)
            self.assertLessEqual(address - SaveEngine.DATA + len(payload), end)

    def test_campaign_selection_writes_only_the_selected_slot_and_confirms_publish(self):
        start, end = slot_boundaries(4)
        for screen in (CAMPAIGN_SERIES, CAMPAIGN_DUEL_SELECTION):
            with self.subTest(screen=screen):
                self.save.write_bytes(self.original)
                engine = SaveEngine(self.save)
                engine.screen = screen
                backup, version = apply_game_save(engine, self.save, self.backups, self.original,
                                                 self.updated, self.version, [(start, end)])
                published, _, digest = read_stable(self.save)
                self.assertEqual(version, digest)
                self.assertEqual(published, self.updated)
                self.assertEqual(published[16:start], self.original[16:start])
                self.assertEqual(published[end:], self.original[end:])
                self.assertEqual((self.backups / backup).read_bytes(), self.original)
                self.assertEqual([deck["name"] for deck in parse_save(published)["decks"]], ["Alterado", "Vizinho"])

    def test_campaign_booster_publishes_balance_and_cards_without_touching_slots(self):
        dp_offset = 0xFE8
        card_id = 4070
        card_offset = CARD_OFFSET + card_id
        self.engine.screen = CAMPAIGN_DUEL_SELECTION
        updated = bytearray(self.original)
        previous_balance, = struct.unpack_from("<q", self.original, dp_offset)
        struct.pack_into("<q", updated, dp_offset, previous_balance - 200)
        updated[card_offset] = (updated[card_offset] & ~7) | 1
        struct.pack_into("<I", updated, 12, save_crc(updated))
        _, version = apply_game_save(self.engine, self.save, self.backups, self.original,
                                     bytes(updated), self.version,
                                     [(dp_offset, dp_offset + 8), (card_offset, card_offset + 1)],
                                     receipt_id="campaign-fixture")
        published, _, digest = read_stable(self.save)
        self.assertEqual(version, digest)
        self.assertEqual(published, updated)
        after = parse_save(published)
        self.assertEqual(after["dp"], previous_balance - 200)
        self.assertEqual(after["collection"]["owned"][str(card_id)], 1)
        self.assertEqual(after["decks"], parse_save(self.original)["decks"])

    def assert_native_write_waits(self):
        start, end = slot_boundaries(4)
        with self.assertRaises(SessionError) as error:
            apply_game_save(self.engine, self.save, self.backups, self.original,
                            self.updated, self.version, [(start, end)])
        self.assertEqual(error.exception.code, "waiting_menu")
        self.assertFalse(self.backups.exists())
        self.assertEqual(self.save.read_bytes(), self.original)
        self.assertEqual(self.engine.writes, [])

    def test_waits_on_duel_deck_editor_and_shop_screens(self):
        for screen in (11, 25, 29):
            with self.subTest(screen=screen):
                self.engine.screen = screen
                self.assert_native_write_waits()

    def test_rejects_a_conflicting_active_save(self):
        self.engine.screen = CAMPAIGN_DUEL_SELECTION
        self.engine.memory[slot_boundaries(4)[0]] ^= 1
        self.assert_native_write_waits()

    def test_rejects_transition_between_allowed_campaign_screens_during_read(self):
        self.engine.screen = CAMPAIGN_SERIES

        def change_screen(address, count):
            data = self.engine.read_bytes(address, count)
            self.engine.screen = CAMPAIGN_DUEL_SELECTION
            return data

        with patch.object(self.engine, "read", side_effect=change_screen):
            self.assert_native_write_waits()

    def test_rejects_memory_change_between_reads(self):
        self.engine.screen = CAMPAIGN_DUEL_SELECTION

        def update_other_slot(address, count):
            data = self.engine.read_bytes(address, count)
            self.engine.memory[slot_boundaries(5)[0]] ^= 1
            return data

        with patch.object(self.engine, "read", side_effect=update_other_slot):
            self.assert_native_write_waits()

    def test_rejects_save_pointer_change_during_read(self):
        self.engine.screen = CAMPAIGN_DUEL_SELECTION
        initial = self.engine.addresses()
        changed = (initial[0] + 16, initial[1])
        with patch.object(self.engine, "addresses", side_effect=[initial, changed, changed]):
            self.assert_native_write_waits()

    def test_editor_uses_one_slot_without_a_companion_copy(self):
        catalog = Catalog()
        catalog.cards = self.cards
        app = create_app(Monitor(self.save, self.directory / "history.sqlite3"), catalog)
        with TestClient(app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 50000)) as client:
            route = "/api/save/slots/4"
            slot = client.get(route).json()
            self.assertEqual(slot["deck"]["name"], "Principal")
            request = {**self.deck, "profile": slot["profile"], "version": slot["version"], "name": "Alterado"}
            with patch("decks.save_session", return_value=nullcontext(self.engine)):
                self.engine.screen = 11
                pending = client.put(route, json=request)
                self.assertEqual(pending.json()["detail"]["code"], "waiting_menu")
                self.assertFalse(self.backups.exists())
                self.engine.screen = MAIN_MENU
                written = client.put(route, json=request)
                self.assertEqual(written.status_code, 200, written.text)
                self.assertEqual(client.put(route, json=request).json()["detail"]["code"], "slot_changed")
            self.assertEqual(written.json()["deck"]["name"], "Alterado")
            self.assertEqual(client.get("/api/save/slots/5").json()["deck"]["name"], "Vizinho")
            self.assertEqual(client.get("/api/records").json()["decks"], [])
        self.assertEqual(self.save.read_bytes(), self.updated)
        self.assertEqual(len(list(self.backups.iterdir())), 1)

    def test_native_slot_confirms_with_unrelated_changes_in_the_same_save(self):
        start, end = slot_boundaries(4)
        neighbor, _ = slot_boundaries(5)
        write = self.engine.write

        def publish_with_game_changes(address, data):
            if address == self.engine.FLAGS + 92:
                self.engine.memory[neighbor:neighbor + 2] = "M".encode("utf-16le")
            write(address, data)

        with patch.object(self.engine, "write", side_effect=publish_with_game_changes):
            _, version = apply_game_save(self.engine, self.save, self.backups, self.original,
                                         self.updated, self.version, [(start, end)])
        disk, _, current = read_stable(self.save)
        self.assertEqual(version, current)
        self.assertEqual(disk[start:end], self.updated[start:end])
        self.assertNotEqual(disk[neighbor:neighbor + 2], self.updated[neighbor:neighbor + 2])

    def test_late_slot_confirmation_survives_restart_without_writing_again(self):
        catalog = Catalog()
        catalog.cards = self.cards
        database = self.directory / "history.sqlite3"
        self.engine.publish = False
        endpoint = "/api/save/slots/4"
        with patch("decks.save_session", return_value=nullcontext(self.engine)), \
                patch("decks.verify_game_closed", side_effect=GameRunning("Jogo aberto", 123)), \
                patch("save_slots.wait_for_save", side_effect=SessionError("save_uncertain")):
            app = create_app(Monitor(self.save, database), catalog)
            with TestClient(app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 50000)) as client:
                slot = client.get(endpoint).json()
                body = {**self.deck, "name": "Alterado", "owner_name": "Dono novo",
                        "profile": slot["profile"], "version": slot["version"]}
                response = client.put(endpoint, json=body)
                self.assertEqual(response.status_code, 409, response.text)
                pending = response.json()["detail"]
                self.assertEqual(pending["code"], "save_uncertain")
                check = endpoint + "/confirmation/" + pending["confirmation"]
                self.assertEqual(client.get(check).json()["state"], "pending")
                self.assertEqual(client.put(endpoint, json=body).json()["detail"]["code"], "slot_pending")
                self.assertEqual(self.save.read_bytes(), self.original)
                self.assertIsNone(client.get(endpoint).json()["deck"].get("owner_name"))

            writes = self.engine.writes[:]
            struct.pack_into("<q", self.engine.memory, 0xFE8, 4500)
            struct.pack_into("<I", self.engine.memory, 12, save_crc(self.engine.memory))
            self.save.write_bytes(self.engine.memory)
            reopened = create_app(Monitor(self.save, database), catalog)
            with TestClient(reopened, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 50000)) as client:
                result = client.get(check).json()
                self.assertEqual(result["state"], "confirmed")
                self.assertEqual(result["deck"]["name"], "Alterado")
                self.assertEqual(result["deck"]["owner_name"], "Dono novo")
                self.assertEqual(client.get(endpoint).json()["version"], result["version"])
                self.assertEqual(client.get(check).json(), result)
        self.assertEqual(self.engine.writes, writes)
        self.assertEqual(len(list(self.backups.iterdir())), 1)

    @unittest.skipUnless(os.name == "nt", "Win32 only")
    def test_win32_adapter_reads_and_writes_test_buffer(self):
        buffer = create_string_buffer(b"test")
        address = addressof(buffer)
        with process_memory(os.getpid(), writable=True) as (image, module, read, write):
            self.assertTrue(image.is_file())
            self.assertGreater(module, 0)
            self.assertEqual(read(address, 4), b"test")
            write(address + 1, b"A")
        self.assertEqual(buffer.value, b"tAst")
