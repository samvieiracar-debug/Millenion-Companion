from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import closing, nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from activity import activity_page
from backend import Monitor
from booster_opening import (MODEL, apply_receipt, companion_receipt_for_digest, draw_from_inventory,
                             register_booster_routes)
from local_access import COOKIE, LocalAccess
from save_reader import CARD_OFFSET, parse_save, save_crc
from save_slots import GameRunning, SaveWriteConflict
from test_backend import fixture
from test_game_session import SaveEngine


BOOSTER = "/api/booster-open/1"
CART = "/api/booster-open/cart"
REMOTE = "/api/booster-open/remote"


def signed_save(*, dp=1_000, shop=True, pack=True, extra_packs=()):
    data = fixture(dp=dp, cards={4008: 2})
    shop_bits = 2 if pack else 0
    for pack_id in extra_packs:
        shop_bits |= 1 << pack_id
    struct.pack_into("<I", data, 0x1B58, shop_bits)
    struct.pack_into("<I", data, 0x1B6C, 4 if shop else 0)
    data[CARD_OFFSET + 4007] = 0xA8
    data[CARD_OFFSET + 4008] = 0xD2
    data[0x37C7] = 0x91
    struct.pack_into("<I", data, 12, save_crc(data))
    return bytes(data)


class BoosterOpeningTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.directory = Path(temp)
        self.save = self.directory / "savegame.dat"
        self.original = signed_save()
        self.save.write_bytes(self.original)
        self.db = self.directory / "test.sqlite3"
        self.monitor = Monitor(self.save, self.db)
        self.catalog = SimpleNamespace(
            packs=[{"id": 1, "name": "First", "price": 400, "common_pool": [4007], "rare_pool": [4008]},
                   {"id": 2, "name": "Second", "price": 500, "common_pool": [4007], "rare_pool": [4008]}],
            cards={card: {"name": f"Card {card}"} for card in (4007, 4008, 4009)},
            starter_owned={4007: 2, 4008: 1},
            starter_status="complete",
        )
        self.access = LocalAccess(8768)
        self.app = self.make_app(self.monitor)
        self.client = self.enterContext(self.host(self.app))
        self.game_closed = self.enterContext(patch("save_slots.verify_game_closed"))

    def make_app(self, monitor):
        app = FastAPI()
        register_booster_routes(app, monitor, self.catalog, self.access)
        return app

    @staticmethod
    def host(app):
        return TestClient(app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 5010))

    def body(self, *, key="test-opening-1", client=None):
        client = client or self.client
        quote = client.get(BOOSTER + "/quote").json()
        return {"idempotency_key": key, "version": quote["version"], "profile": quote["profile"]}

    def poll(self, body, *, client=None):
        client = client or self.client
        return client.get(BOOSTER + "/receipt/" + body["idempotency_key"], params={"profile": body["profile"]})

    def cart_body(self, packs, *, key="test-cart-1"):
        quote = self.client.post(CART + "/quote", json={"packs": packs}).json()
        return {field: quote[field] for field in ("profile", "version", "total_dp")} | {
            "packs": packs, "idempotency_key": key,
        }

    def poll_cart(self, body, *, client=None):
        client = client or self.client
        return client.get(CART + "/receipt/" + body["idempotency_key"], params={"profile": body["profile"]})

    def stored(self):
        with self.monitor.store.connect() as db:
            return db.execute("SELECT * FROM booster_openings ORDER BY rowid").fetchall()

    def backups(self):
        return list((self.directory / "save-backups").glob("*.dat"))

    def test_simulation_ignores_purchase_gates_and_never_writes(self):
        locked = signed_save(dp=0, shop=False, pack=False)
        self.save.write_bytes(locked)
        self.game_closed.side_effect = SaveWriteConflict("Jogo aberto.")
        reply = self.client.post(BOOSTER + "/simulate")
        self.assertEqual(reply.status_code, 200)
        result = reply.json()
        self.assertFalse(result["committed"])
        self.assertEqual([item["rarity"] for item in result["cards"]], ["common"] * 7 + ["rare"])
        self.assertEqual(result["model"], MODEL)
        self.game_closed.assert_not_called()
        self.assertEqual(self.save.read_bytes(), locked)
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.backups(), [])

    def test_simulated_inventory_reports_unknown_copies_when_partial_or_unavailable(self):
        self.catalog.starter_status = "partial"
        result = self.client.post(BOOSTER + "/simulate").json()
        self.assertIsNotNone(result["version"])
        self.assertTrue(all(card["owned_before"] is None and card["owned_after"] is None and card["credited"] is None
                            for card in result["cards"]))
        self.save.unlink()
        result = self.client.post(BOOSTER + "/simulate").json()
        self.assertIsNone(result["version"])
        self.assertEqual(len(result["cards"]), 8)
        self.assertEqual(self.stored(), [])

    def test_third_copy_reduces_weight_in_the_next_booster(self):
        counts = {"4007": 2}
        with patch("booster_opening.DRAW.choices", side_effect=lambda pool, **kwargs: [pool[0]]) as draw:
            pools = ((4007, 4009), (4007, 4008))
            cards = draw_from_inventory(pools, counts, self.catalog.cards, complete=True)
            draw_from_inventory(pools, counts, self.catalog.cards, complete=True)
        self.assertTrue(all(call.kwargs["weights"] == [10, 10] for call in draw.call_args_list[:8]))
        self.assertEqual(draw.call_args_list[8].kwargs["weights"], [1, 10])
        self.assertEqual([(card["owned_before"], card["owned_after"]) for card in cards[:2]], [(2, 3), (3, 3)])

    def test_initial_deck_copies_do_not_change_the_shop_weight(self):
        with patch("booster_opening.DRAW.choices", side_effect=lambda pool, **kwargs: [pool[0]]) as draw:
            cards = draw_from_inventory(((4007, 4008), (4008,)), {"4007": 3, "4008": 3},
                                        self.catalog.cards, complete=True, weight_counts={"4007": 1, "4008": 3})
        self.assertEqual(draw.call_args_list[0].kwargs["weights"], [10, 1])
        self.assertFalse(cards[0]["credited"])

    def test_cart_resumes_at_main_menu_and_writes_one_receipt_through_game(self):
        engine = SaveEngine(self.save)
        engine.screen = 11
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            quote = self.client.post(CART + "/quote", json={"packs": [1, 1]}).json()
            self.assertEqual((quote["can_queue"], quote["can_commit"], quote["code"]), (True, False, "waiting_menu"))
            body = {**self.cart_body([1, 1]), "idempotency_key": "native-two-packs"}
            pending = self.client.post(CART + "/commit", json=body)
            self.assertEqual((pending.status_code, pending.json()["code"]), (409, "waiting_menu"))
            self.assertEqual(self.stored(), [])
            self.assertEqual(self.save.read_bytes(), self.original)
            engine.screen = 8
            engine.advance_counter = True
            struct.pack_into("<I", engine.memory, 16, 12)
            confirmed = self.client.post(CART + "/commit", json=body).json()
            self.assertTrue(confirmed["committed"])
            self.assertEqual(len(confirmed["cards"]), 16)
            self.assertEqual(parse_save(self.save.read_bytes())["dp"], 200)
            self.assertEqual(sha256(self.save.read_bytes()).hexdigest(), confirmed["version"])
            self.assertEqual(struct.unpack_from("<I", self.save.read_bytes(), 16)[0], 13)
            self.assertTrue(self.client.post(CART + "/commit", json=body).json()["replayed"])
        self.assertEqual(len(self.stored()), 1)
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [self.original])

    def test_cart_reveals_reserved_draw_before_save_and_charges_same_receipt_once(self):
        engine = SaveEngine(self.save)
        engine.screen = 11
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            body = self.cart_body([1, 1]) | {"reveal_waiting": True}
            response = self.client.post(CART + "/commit", json=body)
            self.assertEqual(response.status_code, 200, response.text)
            preview = response.json()
            self.assertEqual((preview["committed"], preview["persistence"]), (False, "queued"))
            self.assertEqual(len(preview["cards"]), 16)
            self.assertEqual(self.stored()[0]["state"], "queued")
            self.assertEqual(self.save.read_bytes(), self.original)
            self.assertEqual(engine.writes, [])
            self.assertEqual(self.poll_cart(body).json()["cards"], preview["cards"])
            self.assertEqual(self.client.get(CART + "/latest").json()["reservation"], body)
            self.assertEqual(self.client.post(CART + "/commit", json=body).json()["receipt_id"], preview["receipt_id"])
            other = self.client.post(CART + "/commit", json=body | {"idempotency_key": "another-reservation"})
            self.assertEqual((other.status_code, other.json()["code"]), (409, "reservation_exists"))

            engine.screen = 42
            engine.advance_counter = True
            struct.pack_into("<I", engine.memory, 16, 12)
            response = self.client.post(CART + "/commit", json=body)
            self.assertEqual(response.status_code, 200, response.text)
            confirmed = response.json()
            self.assertTrue(confirmed["committed"])
            self.assertEqual(confirmed["receipt_id"], preview["receipt_id"])
            self.assertEqual(confirmed["cards"], preview["cards"])
            self.assertEqual(parse_save(self.save.read_bytes())["dp"], 200)
            written = list(engine.writes)
            self.assertTrue(self.client.post(CART + "/commit", json=body).json()["replayed"])
            self.assertEqual(engine.writes, written)
            self.assertEqual(len(self.backups()), 1)

    def test_reserved_draw_conflict_preserves_the_newer_save(self):
        engine = SaveEngine(self.save)
        engine.screen = 11
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            body = self.cart_body([1]) | {"reveal_waiting": True}
            response = self.client.post(CART + "/commit", json=body)
            self.assertEqual(response.json()["persistence"], "queued")
            newer = signed_save(dp=900)
            self.save.write_bytes(newer)
            conflict = self.poll_cart(body)
            self.assertEqual((conflict.status_code, conflict.json()["code"]), (409, "version_changed"))
            self.assertEqual(self.client.post(CART + "/commit", json=body).json()["code"], "reservation_cancelled")
            self.assertEqual(self.stored()[0]["state"], "cancelled")
            self.assertEqual(self.save.read_bytes(), newer)
            self.assertEqual(engine.writes, [])

    def test_uncertain_native_write_preserves_the_cards_and_requires_read_only_recovery(self):
        engine = SaveEngine(self.save)
        self.game_closed.side_effect = GameRunning("Jogo aberto.", 321)
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            body = self.cart_body([1]) | {"reveal_waiting": True}
            with patch.object(engine, "write", side_effect=OSError("interrompido")) as write:
                response = self.client.post(CART + "/commit", json=body)
                self.assertEqual(response.status_code, 200, response.text)
                reveal = response.json()
                self.assertEqual((reveal["committed"], reveal["persistence"]), (False, "unconfirmed"))
                self.assertEqual(len(reveal["cards"]), 8)
                self.assertEqual(self.poll_cart(body).json()["cards"], reveal["cards"])
                latest = self.client.get(CART + "/latest").json()
                self.assertEqual(latest["persistence"], "unconfirmed")
                self.assertEqual(latest["reservation"], body)
                self.assertEqual(self.client.post(CART + "/commit", json=body).json()["code"], "result_uncertain")
                self.assertEqual(write.call_count, 1)
            self.assertEqual(self.stored()[0]["state"], "uncertain")
            self.assertEqual(self.save.read_bytes(), self.original)
            self.save.write_bytes(signed_save(dp=950))
            self.assertEqual(self.poll_cart(body).json()["code"], "receipt_stale")
            self.assertEqual(self.client.get(CART + "/latest").json()["code"], "receipt_missing")

    def test_uncertain_cart_can_be_released_after_the_game_closes_with_an_unchanged_save(self):
        engine = SaveEngine(self.save)
        self.game_closed.side_effect = GameRunning("Jogo aberto.", 321)
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            body = self.cart_body([1]) | {"reveal_waiting": True}
            with patch.object(engine, "write", side_effect=OSError("interrompido")):
                self.assertEqual(self.client.post(CART + "/commit", json=body).json()["persistence"], "unconfirmed")
            self.assertEqual(self.poll_cart(body).json()["persistence"], "unconfirmed")
            self.game_closed.side_effect = None
            self.assertEqual(self.poll_cart(body).json()["code"], "reservation_cancelled")
            self.assertEqual(self.stored()[0]["state"], "cancelled")
            self.assertEqual(self.save.read_bytes(), self.original)

    def test_interrupted_cart_journal_is_resumable_from_a_new_client_without_redrawing(self):
        body = self.cart_body([1]) | {"reveal_waiting": True}
        with patch("save_slots.apply_game_save", side_effect=OSError("interrompido")):
            lost = self.client.post(CART + "/commit", json=body)
        self.assertEqual((lost.status_code, lost.json()["code"]), (503, "result_uncertain"))
        self.assertEqual(self.stored()[0]["state"], "pending")
        self.assertEqual(self.save.read_bytes(), self.original)
        with self.host(self.make_app(self.monitor)) as reopened:
            preview = reopened.get(CART + "/latest").json()
            self.assertEqual(preview["persistence"], "queued")
            self.assertEqual(preview["reservation"], body)
            other = reopened.post(CART + "/commit", json=body | {"idempotency_key": "distinct-purchase"})
            self.assertEqual(other.json()["code"], "reservation_exists")
            response = reopened.post(CART + "/commit", json=preview["reservation"])
            self.assertEqual(response.status_code, 200, response.text)
            confirmed = response.json()
        self.assertEqual((confirmed["committed"], confirmed["receipt_id"], confirmed["cards"]),
                         (True, preview["receipt_id"], preview["cards"]))
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 600)

    def test_cart_confirms_session_then_recovers_old_receipt_and_promotes_to_disk(self):
        engine = SaveEngine(self.save)
        engine.publish = False
        self.catalog.cards[4007].update(type="monster", attack=1200, defense=0, level=4)
        with patch("save_slots.save_session", side_effect=lambda *args, **kwargs: nullcontext(engine)):
            body = self.cart_body([1])
            reply = self.client.post(CART + "/commit", json=body)
            self.assertEqual(reply.status_code, 200, reply.text)
            receipt = reply.json()
            self.assertEqual(receipt["persistence"], "session")
            self.assertEqual(len(receipt["cards"]), 8)
            self.assertEqual(receipt["card_info"]["4007"], {"type": "monster", "attack": 1200, "defense": 0, "level": 4})
            self.assertEqual(self.save.read_bytes(), self.original)
            self.assertEqual(self.monitor.state()["data_source"], "session")
            self.assertEqual(self.monitor.data()["dp"], 600)
            self.assertEqual(self.monitor.store.events(), [])
            self.assertEqual([backup.read_bytes() for backup in self.backups()], [self.original])

            # Purchases left in the old version's uncertain state are still recoverable.
            with self.monitor.store.connect() as db:
                db.execute("UPDATE booster_openings SET state='uncertain'")
            writes_before = len(engine.writes)
            latest = self.client.get(CART + "/latest").json()
            self.assertEqual(latest["receipt_id"], receipt["receipt_id"])
            self.assertEqual(latest["cards"], receipt["cards"])
            self.assertEqual(self.poll_cart(body).json()["persistence"], "session")
            self.assertEqual(self.client.post(CART + "/commit", json=body).json()["cards"], receipt["cards"])
            self.assertEqual(len(engine.writes), writes_before)

            quoted = self.client.post(CART + "/quote", json={"packs": [1]}).json()
            self.assertEqual((quoted["code"], quoted["can_queue"], quoted["dp"]), ("awaiting_save", False, 600))
            struct.pack_into("<I", engine.memory, 16, 99)
            struct.pack_into("<I", engine.memory, 12, save_crc(engine.memory))
            self.save.write_bytes(engine.memory)
            self.monitor.tick()
            current = self.client.get(CART + "/latest").json()
            self.assertEqual(current["persistence"], "save")
            self.assertEqual(current["version"], sha256(self.save.read_bytes()).hexdigest())
            self.assertEqual(self.monitor.state()["data_source"], "save")
            event, = self.monitor.store.events()
            self.assertEqual(event["payload"]["booster_opening"]["receipt_id"], receipt["receipt_id"])
            self.assertEqual(len(self.stored()), 1)

    def test_commit_changes_only_expected_bytes_and_replays_with_backup(self):
        body = self.body()
        result = self.client.post(BOOSTER + "/commit", json=body).json()
        updated = self.save.read_bytes()
        self.assertTrue(result["committed"])
        self.assertFalse(result["replayed"])
        self.assertEqual((result["dp_before"], result["dp_after"]), (1_000, 600))
        self.assertEqual(result["version"], sha256(updated).hexdigest())
        self.assertEqual([card["credited"] for card in result["cards"]], [True] + [False] * 7)
        self.assertEqual((updated[CARD_OFFSET + 4007], updated[CARD_OFFSET + 4008]), (0xA9, 0xD2))
        self.assertEqual(parse_save(updated)["dp"], 600)
        changed = {index for index, (before, after) in enumerate(zip(self.original, updated)) if before != after}
        self.assertLessEqual(changed, set(range(12, 16)) | set(range(0xFE8, 0xFF0)) | {CARD_OFFSET + 4007})
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [self.original])
        event, = self.monitor.store.events()
        self.assertEqual(event["payload"]["booster_opening"]["receipt_id"], result["receipt_id"])
        with self.monitor.store.connect() as db:
            receipt = companion_receipt_for_digest(db, result["version"], self.monitor.store.profile)
            self.assertEqual(receipt["receipt_id"], result["receipt_id"])
            self.assertIsNone(companion_receipt_for_digest(db, result["version"], "another-profile"))
        other_pack = self.client.post("/api/booster-open/2/commit", json=body)
        self.assertEqual(other_pack.json()["code"], "idempotency_conflict")
        reopened = Monitor(self.save, self.db)
        with self.host(self.make_app(reopened)) as restart:
            replay = restart.post(BOOSTER + "/commit", json=body).json()
            self.assertEqual(replay, {**result, "replayed": True})
            self.assertEqual(self.poll(body, client=restart).json(), replay)
        self.assertEqual(self.save.read_bytes(), updated)
        self.assertEqual(len(self.backups()), 1)

    def test_purchases_require_good_crc_and_current_version(self):
        body = self.body()
        corrupt = bytearray(self.original)
        corrupt[0xFE8] ^= 8
        self.save.write_bytes(corrupt)
        quote = self.client.get(BOOSTER + "/quote").json()
        self.assertFalse(quote["can_commit"])
        self.assertEqual(quote["code"], "save_corrupt")
        rejected = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((rejected.status_code, rejected.json()["code"]), (409, "save_corrupt"))
        changed = signed_save(dp=2_000)
        self.save.write_bytes(changed)
        rejected = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((rejected.status_code, rejected.json()["code"]), (409, "version_changed"))
        self.assertEqual(self.save.read_bytes(), changed)
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.backups(), [])

    def test_quote_and_commit_enforce_progress_balance_and_complete_starter_data(self):
        for source, code in [(signed_save(shop=False), "shop_locked"),
                             (signed_save(pack=False), "pack_locked"),
                             (signed_save(dp=399), "insufficient_dp"),
                             (signed_save(), "starter_unavailable"),
                             (signed_save(), "game_not_closed")]:
            with self.subTest(code=code):
                self.save.write_bytes(source)
                self.catalog.starter_status = "partial" if code == "starter_unavailable" else "complete"
                self.game_closed.side_effect = GameRunning("Feche o jogo.") if code == "game_not_closed" else None
                quote = self.client.get(BOOSTER + "/quote").json()
                self.assertFalse(quote["can_commit"])
                self.assertEqual(quote["code"], code)
                if code == "game_not_closed":
                    self.assertTrue(quote["game_open"])
                rejected = self.client.post(BOOSTER + "/commit", json=self.body())
                self.assertEqual((rejected.status_code, rejected.json()["code"]), (409, code))
                self.assertEqual(self.save.read_bytes(), source)
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.backups(), [])

    def test_version_is_checked_again_after_staging(self):
        body = self.body()
        changed = signed_save(dp=2_000)

        def verify():
            if self.game_closed.call_count == 3:
                self.save.write_bytes(changed)

        # Quote performed the first check. The second is before journaling and the third just before swapping.
        self.game_closed.side_effect = verify
        result = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((result.status_code, result.json()["code"]), (409, "save_conflict"))
        self.assertEqual(self.save.read_bytes(), changed)
        self.assertEqual(self.backups(), [])
        retry = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((retry.status_code, retry.json()["code"]), (503, "result_uncertain"))
        self.assertEqual(self.save.read_bytes(), changed)

    def test_retry_from_before_digest_uses_persisted_draws(self):
        body = self.body()
        self.assertEqual(self.poll(body).status_code, 404)
        with patch("save_slots.replace_game_save", side_effect=OSError("synthetic staging failure")):
            lost = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((lost.status_code, lost.json()["code"]), (503, "result_uncertain"))
        self.assertEqual(self.save.read_bytes(), self.original)
        self.assertEqual(self.stored()[0]["state"], "pending")
        self.assertEqual(self.poll(body).json()["code"], "opening_pending")
        reopened = Monitor(self.save, self.db)
        with self.host(self.make_app(reopened)) as restart, patch("booster_opening.DRAW.choices") as draw:
            result = restart.post(BOOSTER + "/commit", json=body).json()
            draw.assert_not_called()
        self.assertTrue(result["replayed"])
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 600)
        self.assertEqual(self.stored()[0]["state"], "committed")
        self.assertEqual(len(self.backups()), 1)

    def test_old_receipt_recovers_from_exact_adjacent_snapshots(self):
        body = self.cart_body([1])
        with patch("save_slots.replace_game_save", side_effect=OSError("Lost outcome")):
            self.assertEqual(self.client.post(CART + "/commit", json=body).status_code, 503)
        row, = self.stored()
        receipt = json.loads(row["payload"])
        saved = bytearray(apply_receipt(self.original, receipt))
        saved[0x37C7] ^= 1  # The game may change data outside the monitored fields.
        struct.pack_into("<I", saved, 12, save_crc(saved))
        self.save.write_bytes(saved)
        self.monitor.tick()
        self.assertNotEqual(sha256(saved).hexdigest(), row["after_digest"])
        self.assertIn("possible_pack", self.monitor.store.events()[0]["payload"]["tags"])
        newer = bytearray(saved)
        struct.pack_into("<q", newer, 0xFE8, 720)
        struct.pack_into("<I", newer, 12, save_crc(newer))
        self.save.write_bytes(newer)
        self.monitor.tick()

        reply = self.poll_cart(body)
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json()["evidence"], "snapshot")
        self.assertEqual(reply.json()["cards"], receipt["cards"])
        self.assertEqual(self.client.post(CART + "/commit", json=body).json(), reply.json())
        self.assertEqual(self.save.read_bytes(), newer)
        self.assertEqual(self.stored()[0]["state"], "committed")
        events = self.monitor.store.events()
        self.assertEqual(len(events), 2)
        self.assertNotIn("possible_pack", events[1]["payload"]["tags"])
        self.assertEqual(events[1]["payload"]["booster_opening"]["receipt_id"], receipt["receipt_id"])

    def test_stale_receipt_never_retries_an_unverified_debit(self):
        previous = self.client.post(CART + "/commit", json=self.cart_body([1])).json()
        body = self.cart_body([1], key="unverified-opening")
        with patch("save_slots.replace_game_save", side_effect=OSError("Lost outcome")):
            self.assertEqual(self.client.post(CART + "/commit", json=body).status_code, 503)
        self.assertEqual(self.poll_cart(body).json()["code"], "opening_pending")
        changed = signed_save(dp=2_000)
        self.save.write_bytes(changed)
        self.monitor.tick()
        reply = self.poll_cart(body)
        self.assertEqual((reply.status_code, reply.json()["code"]), (409, "receipt_stale"))
        self.assertEqual(self.stored()[-1]["state"], "uncertain")
        self.assertEqual(self.client.get(CART + "/latest").json()["receipt_id"], previous["receipt_id"])
        self.assertEqual(self.client.post(CART + "/commit", json=body).status_code, 503)
        self.assertTrue(self.client.post(CART + "/quote", json={"packs": [1]}).json()["can_commit"])
        self.assertEqual(self.save.read_bytes(), changed)

    def test_retry_from_after_digest_without_second_debit(self):
        body = self.body()
        self.monitor.tick()
        interrupted = sqlite3.OperationalError("interrupted")
        with patch("booster_opening.set_receipt_state", side_effect=interrupted), \
                patch("backend.companion_receipt_for_digest", side_effect=interrupted):
            lost = self.client.post(BOOSTER + "/commit", json=body)
        self.assertEqual((lost.status_code, lost.json()["code"]), (503, "result_uncertain"))
        self.assertEqual(self.stored()[0]["state"], "pending")
        updated = self.save.read_bytes()
        self.game_closed.side_effect = SaveWriteConflict("O jogo abriu.")
        reopened = Monitor(self.save, self.db)
        with self.host(self.make_app(reopened)) as restart:
            result = restart.post(BOOSTER + "/commit", json=body).json()
            self.assertEqual(result, self.poll(body, client=restart).json())
        self.assertTrue(result["replayed"])
        self.assertEqual(self.save.read_bytes(), updated)
        self.assertEqual(parse_save(updated)["dp"], 600)
        self.assertEqual(len(self.backups()), 1)

    def test_observed_after_digest_recovers_receipt_even_if_save_later_changes(self):
        body = self.body()
        with patch("booster_opening.set_receipt_state", side_effect=sqlite3.OperationalError("interrupted")):
            self.assertEqual(self.client.post(BOOSTER + "/commit", json=body).status_code, 503)
        self.assertEqual(self.stored()[0]["state"], "committed")
        event, = self.monitor.store.events()
        self.assertEqual(event["origin"], "companion")
        with self.monitor.store.connect() as db:
            receipt = companion_receipt_for_digest(db, sha256(self.save.read_bytes()).hexdigest(), body["profile"])
        self.save.write_bytes(signed_save(dp=9_000))
        self.assertEqual(self.client.post(BOOSTER + "/commit", json=body).json()["receipt_id"], receipt["receipt_id"])
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 9_000)

    def test_poll_records_proof_of_replacement_before_save_advances(self):
        body = self.body()
        with patch("booster_opening.set_receipt_state", side_effect=sqlite3.OperationalError("interrupted")):
            self.assertEqual(self.client.post(BOOSTER + "/commit", json=body).status_code, 503)
        receipt = self.poll(body).json()
        self.assertTrue(receipt["committed"])
        self.save.write_bytes(signed_save(dp=9_000))
        self.assertEqual(self.client.post(BOOSTER + "/commit", json=body).json(), receipt)

    def test_one_revision_cannot_win_two_simultaneous_confirmations(self):
        first = self.body()
        second = {**first, "idempotency_key": "test-opening-2"}
        with ThreadPoolExecutor(max_workers=2) as executor:
            replies = list(executor.map(lambda body: self.client.post(BOOSTER + "/commit", json=body), (first, second)))
        self.assertCountEqual([reply.status_code for reply in replies], [200, 409])
        blocked, = [reply for reply in replies if reply.status_code == 409]
        self.assertEqual(blocked.json()["code"], "version_changed")
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 600)
        self.assertEqual(len(self.backups()), 1)

    def test_following_commit_keeps_both_published_openings(self):
        first = self.body()
        first_replaced = Event()
        publish = Event()
        tick = self.monitor.tick

        def monitor_tick():
            if parse_save(self.save.read_bytes())["dp"] == 600 and not first_replaced.is_set():
                first_replaced.set()
                if not publish.wait(3):
                    raise TimeoutError("Test did not release the first observation.")
            tick()

        def submit(body):
            return self.client.post(BOOSTER + "/commit", json=body)

        with patch.object(self.monitor, "tick", side_effect=monitor_tick), ThreadPoolExecutor(max_workers=2) as executor:
            first_reply = executor.submit(submit, first)
            try:
                self.assertTrue(first_replaced.wait(2))
                second = self.body(key="test-opening-2")
                second_reply = executor.submit(submit, second)
                with self.assertRaises(TimeoutError):
                    second_reply.result(timeout=0.1)
            finally:
                publish.set()
            self.assertEqual(first_reply.result(timeout=3).status_code, 200)
            self.assertEqual(second_reply.result(timeout=3).status_code, 200)
        events = self.monitor.store.events()
        self.assertEqual([event["payload"]["booster_opening"]["dp_after"] for event in events], [200, 600])
        self.assertEqual([event["origin"] for event in events], ["companion", "companion"])

    def test_remote_opt_in_requires_host_active_token_and_current_profile(self):
        self.access.address = "192.168.1.20"
        self.access.server = object()
        self.access.secret = "paired-token"
        with TestClient(self.app, base_url="http://192.168.1.20:8768",
                        client=("192.168.1.47", 5011), cookies={COOKIE: self.access.secret}) as remote:
            self.assertFalse(remote.get(REMOTE).json()["enabled"])
            self.assertEqual(remote.put(REMOTE, json={"enabled": True}).status_code, 403)
            body = self.body(client=remote)
            self.assertEqual(remote.post(BOOSTER + "/commit", json=body).json()["code"], "remote_disabled")
            self.assertEqual(remote.post(BOOSTER + "/simulate").status_code, 200)
            self.assertTrue(self.client.put(REMOTE, json={"enabled": True, "profile": body["profile"]}).json()["enabled"])
            self.assertTrue(remote.get(BOOSTER + "/quote").json()["can_commit"])
            self.access.secret = "replaced-token"
            self.assertEqual(remote.post(BOOSTER + "/commit", json=body).status_code, 401)
            remote.cookies.set(COOKIE, self.access.secret)
            self.assertEqual(remote.post(BOOSTER + "/commit", json=body).json()["code"], "remote_disabled")
            self.assertTrue(self.client.put(REMOTE, json={"enabled": True}).json()["enabled"])
            alternate_path = self.directory / "alternate.dat"
            alternate_path.write_bytes(self.original)
            alternate = Monitor(alternate_path, self.db)
            with self.monitor.lock:
                self.monitor.store, self.monitor.save = alternate.store, alternate.save
            self.assertFalse(remote.get(REMOTE).json()["enabled"])
            self.assertEqual(remote.post(BOOSTER + "/commit", json=body).json()["code"], "profile_changed")
            self.assertEqual(self.client.put(REMOTE, json={"enabled": True, "profile": body["profile"]}).status_code, 409)
            self.assertTrue(self.client.put(REMOTE, json={"enabled": True}).json()["enabled"])
            outcome = remote.post(BOOSTER + "/commit", json=self.body(client=remote))
            self.assertEqual(outcome.status_code, 200)
        self.assertEqual(alternate_path.read_bytes()[0xFE8:0xFF0], struct.pack("<q", 600))
        self.assertEqual(self.save.read_bytes(), self.original)

    def test_history_store_can_open_a_database_without_journal_table(self):
        with closing(sqlite3.connect(":memory:")) as db:
            self.assertIsNone(companion_receipt_for_digest(db, "digest", "profile"))

    def test_mixed_cart_quotes_writes_and_replays_one_receipt_in_order(self):
        original = signed_save(dp=2_000, extra_packs=(2,))
        self.save.write_bytes(original)
        pack_ids = [2, 1, 2]
        quote = self.client.post(CART + "/quote", json={"packs": pack_ids}).json()
        self.assertTrue(quote["can_commit"])
        self.assertEqual((quote["dp"], quote["total_dp"], quote["dp_after"]), (2_000, 1_400, 600))
        self.assertEqual(quote["packs"], [
            {"id": 2, "name": "Second", "price": 500, "unlocked": True},
            {"id": 1, "name": "First", "price": 400, "unlocked": True},
            {"id": 2, "name": "Second", "price": 500, "unlocked": True},
        ])
        body = self.cart_body(pack_ids)
        response = self.client.post(CART + "/commit", json=body)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result["committed"])
        self.assertFalse(result["replayed"])
        self.assertEqual((result["dp_before"], result["cost_dp"], result["dp_after"]), (2_000, 1_400, 600))
        self.assertEqual([booster["pack_id"] for booster in result["boosters"]], pack_ids)
        self.assertEqual([booster["cost_dp"] for booster in result["boosters"]], [500, 400, 500])
        for booster in result["boosters"]:
            self.assertEqual([card["rarity"] for card in booster["cards"]], ["common"] * 7 + ["rare"])
        self.assertEqual(result["cards"], [card for booster in result["boosters"] for card in booster["cards"]])
        self.assertEqual([card["credited"] for card in result["cards"]], [True] + [False] * 23)
        self.assertEqual(result["boosters"][1]["cards"][0]["owned_before"], 3)
        updated = self.save.read_bytes()
        self.assertEqual(updated[CARD_OFFSET + 4007], 0xA9)
        self.assertEqual(updated[CARD_OFFSET + 4008], 0xD2)
        self.assertEqual(result["version"], sha256(updated).hexdigest())
        self.assertEqual(parse_save(updated)["dp"], 600)
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])

        replay = {**result, "replayed": True}
        restarted = Monitor(self.save, self.db)
        with self.host(self.make_app(restarted)) as client:
            self.assertEqual(self.poll_cart(body, client=client).json(), replay)
            self.assertEqual(client.post(CART + "/commit", json=body).json(), replay)
            for changes in ({"packs": [1, 2, 2]}, {"total_dp": 1_399}, {"version": "0" * 64}):
                conflict = client.post(CART + "/commit", json=body | changes)
                self.assertEqual((conflict.status_code, conflict.json()["code"]), (409, "idempotency_conflict"))
            self.assertEqual(self.poll(body, client=client).json()["code"], "receipt_missing")
            self.assertEqual(client.post(BOOSTER + "/commit", json=body).json()["code"], "idempotency_conflict")
        opening, = activity_page(self.monitor.store, category="boosters", evidence="companion")["items"]
        self.assertEqual((opening["title"], opening["dp_delta"]), ("booster_opened", -1_400))
        self.assertEqual(opening["opening"]["boosters"], result["boosters"])
        self.assertEqual(len(self.stored()), 1)
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(self.save.read_bytes(), updated)

    def test_large_cart_simulates_locked_and_rejects_empty_cart_or_bad_ids(self):
        original = signed_save(dp=0, shop=False)
        self.save.write_bytes(original)
        self.game_closed.side_effect = GameRunning("Jogo aberto.")
        result = self.client.post(CART + "/simulate", json={"packs": [2, 1] * 6}).json()
        self.assertFalse(result["committed"])
        self.assertEqual((result["dp_before"], result["cost_dp"], result["dp_after"]), (0, 5_400, None))
        self.assertEqual(len(result["boosters"]), 12)
        self.assertEqual(len(result["cards"]), 96)
        for packs in ([], [True], ["1"], [0], [-1]):
            with self.subTest(packs=packs):
                invalid = self.client.post(CART + "/quote", json={"packs": packs})
                self.assertEqual(invalid.status_code, 422)
        self.assertEqual(self.client.post(CART + "/quote", json={"packs": [99]}).json()["code"], "pack_missing")
        self.game_closed.assert_not_called()
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.backups(), [])
        self.assertEqual(self.save.read_bytes(), original)

    def test_cart_rejects_locked_pack_insufficient_total_and_price_change_before_writing(self):
        for source, code, unlocked in (
            (signed_save(), "pack_locked", [True, False]),
            (signed_save(dp=899, extra_packs=(2,)), "insufficient_dp", [True, True]),
        ):
            with self.subTest(code=code):
                self.save.write_bytes(source)
                quote = self.client.post(CART + "/quote", json={"packs": [1, 2]}).json()
                self.assertFalse(quote["can_commit"])
                self.assertEqual(quote["code"], code)
                self.assertEqual([pack["unlocked"] for pack in quote["packs"]], unlocked)
                response = self.client.post(CART + "/commit", json=self.cart_body([1, 2]))
                self.assertEqual((response.status_code, response.json()["code"]), (409, code))
                self.assertEqual(self.save.read_bytes(), source)
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        body = self.cart_body([1, 2])
        self.catalog.packs[1]["price"] = 510
        response = self.client.post(CART + "/commit", json=body)
        self.assertEqual((response.status_code, response.json()["code"]), (409, "price_changed"))
        self.assertEqual(self.save.read_bytes(), original)
        self.assertEqual(self.stored(), [])
        self.assertEqual(self.backups(), [])

    def test_cart_recovers_failed_replace_with_the_same_draw_and_one_backup(self):
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        body = self.cart_body([1, 2])
        replace = Path.replace

        def fail_save_replace(path, target):
            if target == self.save:
                raise OSError("Interrupted rename")
            return replace(path, target)

        with patch.object(Path, "replace", autospec=True, side_effect=fail_save_replace):
            response = self.client.post(CART + "/commit", json=body)
        self.assertEqual((response.status_code, response.json()["code"]), (503, "result_uncertain"))
        self.assertEqual(self.poll_cart(body).json()["code"], "opening_pending")
        self.assertEqual(self.save.read_bytes(), original)
        self.assertEqual(self.backups(), [])
        with patch("booster_opening.DRAW.choices") as draw:
            replay = self.client.post(CART + "/commit", json=body).json()
            draw.assert_not_called()
        self.assertTrue(replay["committed"])
        self.assertTrue(replay["replayed"])
        self.assertEqual(self.poll_cart(body).json(), replay)
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 100)
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])
        self.assertEqual(len(self.monitor.store.events()), 1)

    def test_cart_retains_backup_if_rename_takes_effect_before_error(self):
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        body = self.cart_body([2, 1])
        replace = Path.replace

        def interrupted_after_save_replace(path, target):
            replaced = replace(path, target)
            if target == self.save:
                raise OSError("Interrupted after rename")
            return replaced

        with patch.object(Path, "replace", autospec=True, side_effect=interrupted_after_save_replace):
            response = self.client.post(CART + "/commit", json=body)
        self.assertEqual((response.status_code, response.json()["code"]), (503, "result_uncertain"))
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])
        self.assertTrue(self.poll_cart(body).json()["committed"])
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 100)
        self.assertEqual(len(self.monitor.store.events()), 1)

    def test_cart_reuses_retained_backup_when_rename_outcome_cannot_be_verified(self):
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        body = self.cart_body([2, 1])
        replace = Path.replace

        def fail_save_replace(path, target):
            if target == self.save:
                raise OSError("Interrupted rename")
            return replace(path, target)

        with (
            patch.object(Path, "replace", autospec=True, side_effect=fail_save_replace),
            patch("save_slots.read_stable", side_effect=[(original, 0, body["version"]), OSError("Unavailable")]),
        ):
            response = self.client.post(CART + "/commit", json=body)
        self.assertEqual((response.status_code, response.json()["code"]), (503, "result_uncertain"))
        backup, = self.backups()
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(self.poll_cart(body).json()["code"], "opening_pending")
        self.assertTrue(self.client.post(CART + "/commit", json=body).json()["replayed"])
        self.assertEqual(self.backups(), [backup])
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 100)

    def test_cart_and_single_opening_share_one_write_slot(self):
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        single = self.body()
        cart = self.cart_body([2, 1])
        with ThreadPoolExecutor(max_workers=2) as executor:
            single_reply = executor.submit(self.client.post, BOOSTER + "/commit", json=single)
            cart_reply = executor.submit(self.client.post, CART + "/commit", json=cart)
            self.assertCountEqual([single_reply.result().status_code, cart_reply.result().status_code], [200, 409])
        winner, loser = sorted([single_reply.result(), cart_reply.result()], key=lambda reply: reply.status_code)
        self.assertEqual(loser.json()["code"], "version_changed")
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 1_000 - winner.json()["cost_dp"])
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])
        self.assertEqual(len(self.monitor.store.events()), 1)

    def test_paired_device_resumes_same_cart_after_pairing_expires(self):
        original = signed_save(extra_packs=(2,))
        self.save.write_bytes(original)
        body = self.cart_body([1, 2])
        self.access.address = "192.168.1.20"
        self.access.server = object()
        self.access.secret = "paired-token"
        authorization = {"enabled": True, "profile": body["profile"]}
        self.assertTrue(self.client.put(REMOTE, json=authorization).json()["enabled"])
        with TestClient(self.app, base_url="http://192.168.1.20:8768",
                        client=("192.168.1.47", 5011), cookies={COOKIE: self.access.secret}) as remote:
            with patch("save_slots.replace_game_save", side_effect=OSError("Interrupted staging")):
                self.assertEqual(remote.post(CART + "/commit", json=body).json()["code"], "result_uncertain")
            self.access.secret = "fresh-token"
            expired = self.poll_cart(body, client=remote)
            self.assertEqual((expired.status_code, expired.json()["code"]), (401, "pairing_expired"))
            remote.cookies.set(COOKIE, self.access.secret)
            self.assertEqual(self.poll_cart(body, client=remote).json()["code"], "opening_pending")
            self.assertEqual(remote.post(CART + "/commit", json=body).json()["code"], "remote_disabled")
            self.assertTrue(self.client.put(REMOTE, json=authorization).json()["enabled"])
            self.assertTrue(remote.post(CART + "/commit", json=body).json()["replayed"])
        self.assertEqual(parse_save(self.save.read_bytes())["dp"], 100)
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])


if __name__ == "__main__":
    unittest.main()
