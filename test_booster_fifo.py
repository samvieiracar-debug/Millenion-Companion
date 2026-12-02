from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
import struct
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import Monitor, create_app
from game_data import Catalog
from game_session import MAIN_MENU
from local_access import COOKIE
from save_reader import parse_save, save_crc
from save_slots import GameRunning
from test_booster_opening import signed_save
from test_game_session import SaveEngine


CART = "/api/booster-open/cart"
QUEUE = CART + "/queue"
REMOTE = "/api/booster-open/remote"
INITIAL_DP = 1_750


class BoosterQueueTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.save = self.directory / "savegame.dat"
        self.initial = signed_save(dp=INITIAL_DP, extra_packs=(2,))
        self.save.write_bytes(self.initial)
        self.database = self.directory / "test.sqlite3"

        self.catalog = Catalog()
        self.catalog.game_dir = self.directory
        self.catalog.packs = [
            {"id": 1, "name": "First", "price": 400, "cards": [4007, 4008],
             "common_pool": [4007], "rare_pool": [4008]},
            {"id": 2, "name": "Second", "price": 500, "cards": [4009, 4008],
             "common_pool": [4009], "rare_pool": [4008]},
        ]
        self.catalog.cards = {card: {"id": card, "name": f"Card {card}"} for card in (4007, 4008, 4009)}
        self.catalog.starter_owned = {4007: 2, 4008: 1}
        self.catalog.starter_status = "complete"

        self.engine = SaveEngine(self.save)
        self.engine.screen = 11
        self.engine.advance_counter = True
        self.enterContext(patch("save_slots.verify_game_closed", side_effect=GameRunning("Fixture running", 1234)))
        self.enterContext(patch("save_slots.save_session", side_effect=self.open_session))
        self.monitor, self.app, self.client = self.reopen()

    def open_session(self, save, game_dir, **kwargs):
        self.assertEqual((save, game_dir), (self.save, self.directory))
        return nullcontext(self.engine)

    def reopen(self):
        monitor = Monitor(self.save, self.database)
        monitor.tick()
        app = create_app(monitor, self.catalog)
        # Constructing without entering TestClient keeps the background worker stopped.
        client = TestClient(app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 5010))
        self.addCleanup(client.close)
        return monitor, app, client

    def queue_body(self, key, packs, client=None):
        client = client or self.client
        quote = client.post(QUEUE + "/quote", json={"packs": packs})
        self.assertEqual(quote.status_code, 200, quote.text)
        quote = quote.json()
        return quote, {name: quote[name] for name in ("version", "profile", "total_dp")} | {
            "packs": packs, "idempotency_key": key, "reveal_waiting": True,
        }

    def enqueue(self, body, client=None):
        response = (client or self.client).post(QUEUE, json=body)
        self.assertIn(response.status_code, (200, 201), response.text)
        return response.json()

    def receipt(self, body, client=None):
        response = (client or self.client).get(
            f"{QUEUE}/{body['idempotency_key']}", params={"profile": body["profile"]},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def disk_dp(self):
        return parse_save(self.save.read_bytes())["dp"]

    def memory_dp(self):
        return parse_save(self.engine.memory)["dp"]

    def apply_count(self):
        return sum(address == SaveEngine.FLAGS + 92 for address, _ in self.engine.writes)

    def publish_memory(self):
        # The game may change its own counter between the RAM receipt and the disk write.
        counter, = struct.unpack_from("<I", self.engine.memory, 16)
        struct.pack_into("<I", self.engine.memory, 16, counter + 2)
        struct.pack_into("<I", self.engine.memory, 12, save_crc(self.engine.memory))
        self.save.write_bytes(self.engine.memory)

    def test_orders_reveal_immediately_and_reserve_cumulative_dp(self):
        orders = []
        for index, pack_id, before, after in ((1, 1, 1750, 1350), (2, 2, 1350, 850), (3, 1, 850, 450)):
            quote, order = self.queue_body(f"queue-waiting-{index}", [pack_id])
            self.assertTrue(quote["can_queue"], quote)
            self.assertEqual(quote["dp_after"], after)
            preview = self.enqueue(order)
            self.assertEqual((preview["committed"], preview["persistence"], preview["queue_state"]),
                             (False, "queued", "waiting"))
            self.assertEqual((preview["dp_before"], preview["dp_after"]), (before, after))
            self.assertEqual([booster["pack_id"] for booster in preview["boosters"]], [pack_id])
            self.assertEqual(len(preview["cards"]), 8)
            orders.append((order, preview))

        with patch("booster_opening.DRAW.choices", side_effect=AssertionError("An accepted order redrew")):
            order, preview = orders[0]
            retry = self.enqueue(order)
            self.assertEqual((retry["receipt_id"], retry["cards"]), (preview["receipt_id"], preview["cards"]))

        state = self.client.get(QUEUE).json()
        self.assertEqual(state["reserved_dp"], 1300)
        self.assertEqual([entry["position"] for entry in state["orders"]], [1, 2, 3])
        self.assertEqual([entry["packs"] for entry in state["orders"]], [[1], [2], [1]])
        first_credits = [card for card in orders[0][1]["cards"] if card["id"] == 4007 and card["credited"]]
        self.assertEqual(len(first_credits), 1)
        repeated = [card for card in orders[2][1]["cards"] if card["id"] == 4007]
        self.assertTrue(repeated)
        self.assertTrue(all(card["owned_before"] == 3 and not card["credited"] for card in repeated))
        quote, order = self.queue_body("queue-over-budget", [2])
        self.assertFalse(quote["can_queue"])
        rejected = self.client.post(QUEUE, json=order)
        self.assertEqual((rejected.status_code, rejected.json()["code"]), (409, "insufficient_dp"))
        self.app.state.booster_fifo.advance()
        self.assertEqual(self.engine.writes, [])
        self.assertEqual(self.save.read_bytes(), self.initial)

    def test_restart_waits_for_disk_and_applies_every_receipt_only_once(self):
        engine = self.engine
        engine.screen = MAIN_MENU
        engine.publish = False
        _, first = self.queue_body("queue-first", [1])
        first_preview = self.enqueue(first)
        self.app.state.booster_fifo.advance()
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1750, 1350, 1))
        self.assertEqual(self.receipt(first)["persistence"], "session")

        quote, second = self.queue_body("queue-second", [2])
        self.assertTrue(quote["can_queue"], quote)
        self.assertEqual(quote["dp_after"], 850)
        second_preview = self.enqueue(second)
        _, third = self.queue_body("queue-third", [1])
        third_preview = self.enqueue(third)

        _, reopened, client = self.reopen()
        self.assertEqual(self.receipt(first, client)["persistence"], "session")
        self.assertEqual(self.receipt(second, client)["cards"], second_preview["cards"])
        self.assertEqual(self.receipt(third, client)["cards"], third_preview["cards"])
        fifo = reopened.state.booster_fifo

        with patch("booster_opening.DRAW.choices", side_effect=AssertionError("A recovered order redrew")):
            for _ in range(2):
                fifo.advance()
            self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1750, 1350, 1))

            pending = ((first, first_preview, 1350), (second, second_preview, 850), (third, third_preview, 450))
            for position, (order, preview, expected_dp) in enumerate(pending, start=1):
                self.assertEqual((self.memory_dp(), self.apply_count()), (expected_dp, position))
                self.publish_memory()
                for _ in range(3):
                    fifo.advance()
                    result = self.receipt(order, client)
                    following_started = position == len(pending) or self.apply_count() == position + 1
                    if result["queue_state"] == "confirmed" and following_started:
                        break
                self.assertEqual((result["queue_state"], result["persistence"]), ("confirmed", "save"))
                self.assertEqual((result["receipt_id"], result["cards"]), (preview["receipt_id"], preview["cards"]))
                self.assertEqual(self.disk_dp(), expected_dp)

        fifo.advance()
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (450, 450, 3))
        self.assertEqual(client.get(QUEUE).json()["reserved_dp"], 0)
        self.assertEqual(len(list((self.directory / "save-backups").glob("*.dat"))), 3)

    def test_custom_batch_uses_the_exact_balance_after_earlier_reservations(self):
        original = signed_save(dp=6_400, extra_packs=(2,))
        self.save.write_bytes(original)
        self.engine.memory[:] = original
        _, first = self.queue_body("queue-reserve-before-custom", [1])
        self.enqueue(first)

        packs = [1, 2] * 4 + [1] * 6
        too_large, excess = self.queue_body("queue-custom-beyond-dp", [*packs, 1])
        self.assertEqual((too_large["dp"], too_large["code"], too_large["can_queue"]),
                         (6_000, "insufficient_dp", False))
        rejected = self.client.post(QUEUE, json=excess)
        self.assertEqual((rejected.status_code, rejected.json()["code"]), (409, "insufficient_dp"))

        quote, ticket = self.queue_body("queue-custom-exact-dp", packs)
        self.assertEqual((quote["can_queue"], quote["reserved_dp"], quote["total_dp"], quote["dp_after"]),
                         (True, 400, 6_000, 0))
        result = self.enqueue(ticket)
        self.assertEqual([booster["pack_id"] for booster in result["boosters"]], packs)
        self.assertEqual(len(result["cards"]), 14 * 8)
        self.assertEqual(self.enqueue(ticket)["receipt_id"], result["receipt_id"])
        self.assertEqual(self.client.get(QUEUE).json()["reserved_dp"], 6_400)
        self.assertEqual(self.save.read_bytes(), original)

        self.engine.screen = MAIN_MENU
        fifo = self.app.state.booster_fifo
        self.assertTrue(fifo.advance())
        self.assertTrue(fifo.advance())
        reopened = self.receipt(ticket)
        self.assertEqual((reopened["queue_state"], reopened["dp_after"], self.disk_dp(), self.apply_count()),
                         ("confirmed", 0, 0, 2))

    def test_paired_and_local_clients_cannot_overbook_the_same_balance(self):
        initial = signed_save(dp=900, extra_packs=(2,))
        self.save.write_bytes(initial)
        self.engine.memory[:] = initial
        access = self.app.state.access
        access.address = "192.168.1.20"
        access.server = object()
        access.secret = "booster-fifo-fixture-token"
        auth = {"enabled": True, "profile": self.monitor.store.profile}
        self.assertTrue(self.client.put(REMOTE, json=auth).json()["enabled"])
        remote = TestClient(self.app, base_url="http://192.168.1.20:8768",
                            client=("192.168.1.22", 5011), cookies={COOKIE: access.secret})
        self.addCleanup(remote.close)
        _, local_body = self.queue_body("queue-race-local", [2])
        _, remote_body = self.queue_body("queue-race-paired", [2], remote)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(client.post, QUEUE, json=body)
                       for client, body in ((self.client, local_body), (remote, remote_body))]
            winner, loser = sorted((future.result(timeout=5) for future in results), key=lambda r: r.status_code)
        self.assertIn(winner.status_code, (200, 201), winner.text)
        self.assertEqual((loser.status_code, loser.json()["code"]), (409, "insufficient_dp"))
        self.assertEqual(self.client.get(QUEUE).json()["reserved_dp"], 500)
        self.assertEqual(self.save.read_bytes(), initial)
        self.assertEqual(self.engine.writes, [])

    def test_fifo_queues_behind_unpublished_legacy_receipt_and_blocks_new_legacy_commit(self):
        self.engine.screen = MAIN_MENU
        self.engine.publish = False
        quote = self.client.post(CART + "/quote", json={"packs": [1]}).json()
        legacy = {field: quote[field] for field in ("profile", "version", "total_dp")} | {
            "packs": [1], "idempotency_key": "legacy-before-fifo",
        }
        started = self.client.post(CART + "/commit", json=legacy)
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(started.json()["persistence"], "session")
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1750, 1350, 1))

        quote, order = self.queue_body("fifo-after-legacy", [2])
        self.assertTrue(quote["can_queue"], quote)
        self.assertEqual(quote["dp_after"], 850)
        reserved = self.enqueue(order)
        self.assertEqual((reserved["dp_before"], reserved["dp_after"]), (1350, 850))
        fifo = self.app.state.booster_fifo
        fifo.advance()
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1750, 1350, 1))

        self.publish_memory()
        fresh = self.client.post(CART + "/quote", json={"packs": [1]}).json()
        competing = legacy | {"version": fresh["version"], "idempotency_key": "legacy-after-fifo"}
        blocked = self.client.post(CART + "/commit", json=competing)
        self.assertEqual((blocked.status_code, blocked.json()["code"]), (409, "reservation_exists"))
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1350, 1350, 1))

        self.engine.publish = True
        fifo.advance()
        saved = self.receipt(order)
        self.assertEqual((saved["persistence"], saved["receipt_id"]), ("save", reserved["receipt_id"]))
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (850, 850, 2))

    def test_previous_quote_still_works_when_earlier_order_publishes(self):
        self.engine.screen = MAIN_MENU
        self.engine.publish = False
        _, first = self.queue_body("queue-publishes-first", [1])
        self.enqueue(first)
        fifo = self.app.state.booster_fifo
        fifo.advance()
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1750, 1350, 1))

        quote, second = self.queue_body("queue-before-sha-change", [2])
        self.assertEqual((quote["can_queue"], quote["dp_after"]), (True, 850))
        over_quote, too_expensive = self.queue_body("queue-needs-new-balance", [1, 2])
        self.assertTrue(over_quote["can_queue"])

        self.publish_memory()
        fresh, _ = self.queue_body("queue-fresh-quote-only", [2])
        self.assertNotEqual(fresh["version"], second["version"])
        wrong_price = self.client.post(QUEUE, json=second | {"total_dp": 499})
        self.assertEqual((wrong_price.status_code, wrong_price.json()["code"]), (409, "price_changed"))
        accepted = self.enqueue(second)
        self.assertEqual((accepted["dp_before"], accepted["dp_after"]), (1350, 850))
        denied = self.client.post(QUEUE, json=too_expensive)
        self.assertEqual((denied.status_code, denied.json()["code"]), (409, "insufficient_dp"))
        with patch("booster_opening.DRAW.choices", side_effect=AssertionError("A stale quote redrew")):
            self.assertEqual(self.enqueue(second)["receipt_id"], accepted["receipt_id"])
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1350, 1350, 1))

    def test_legacy_applied_receipt_releases_with_new_authoritative_save_and_no_fifo(self):
        self.engine.screen = MAIN_MENU
        self.engine.publish = False
        quote = self.client.post(CART + "/quote", json={"packs": [1]}).json()
        legacy = {field: quote[field] for field in ("profile", "version", "total_dp")} | {
            "packs": [1], "idempotency_key": "legacy-stale-side-effect",
        }
        started = self.client.post(CART + "/commit", json=legacy)
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(started.json()["persistence"], "session")
        newer = signed_save(dp=1900, extra_packs=(2,))
        self.save.write_bytes(newer)
        self.assertFalse(self.app.state.booster_fifo.advance())
        self.assertFalse(self.queue_body("while-old-session-is-live", [2])[0]["can_queue"])
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (1900, 1350, 1))

        self.engine.memory[:] = newer
        self.assertTrue(self.app.state.booster_fifo.advance())
        quote, order = self.queue_body("after-legacy-recovery", [2])
        self.assertEqual((quote["can_queue"], quote["dp"], quote["dp_after"]), (True, 1900, 1400))
        replay = self.client.post(CART + "/commit", json=legacy)
        self.assertEqual((replay.status_code, replay.json()["code"]), (409, "receipt_stale"))
        latest = self.client.get(CART + "/latest")
        self.assertEqual((latest.status_code, latest.json()["code"]), (404, "receipt_missing"))
        self.assertEqual(self.save.read_bytes(), newer)
        self.assertEqual(self.apply_count(), 1)
        self.assertEqual(self.enqueue(order)["queue_state"], "waiting")

    def test_uncertain_fifo_order_keeps_receipt_and_releases_reservation_without_replaying(self):
        self.engine.screen = MAIN_MENU
        self.engine.publish = False
        _, ticket = self.queue_body("unverified-fifo-order", [1])
        original = self.enqueue(ticket)
        fifo = self.app.state.booster_fifo
        fifo.advance()
        self.assertEqual(self.apply_count(), 1)

        newer = signed_save(dp=1800, extra_packs=(2,))
        self.save.write_bytes(newer)
        self.engine.memory[:] = newer
        self.assertTrue(fifo.advance())
        receipt = self.receipt(ticket)
        self.assertEqual((receipt["queue_state"], receipt["persistence"], receipt["committed"]),
                         ("unverified", "unconfirmed", False))
        self.assertEqual((receipt["receipt_id"], receipt["cards"]), (original["receipt_id"], original["cards"]))
        orders = self.client.get(QUEUE).json()
        self.assertEqual(orders["reserved_dp"], 0)
        self.assertIsNone(orders["orders"][0]["position"])
        self.assertEqual(self.enqueue(ticket)["queue_state"], "unverified")
        self.assertEqual(self.apply_count(), 1)
        self.assertEqual(self.save.read_bytes(), newer)

        self.engine.publish = True
        _, following = self.queue_body("after-unverified-fifo-order", [2])
        self.enqueue(following)
        self.assertTrue(fifo.advance())
        self.assertEqual((self.disk_dp(), self.apply_count()), (1300, 2))
        self.assertEqual(self.receipt(following)["queue_state"], "confirmed")

    def test_native_confirmation_uses_dp_and_collection_even_with_other_changes(self):
        self.engine.screen = MAIN_MENU

        def publish(address, data):
            if address == SaveEngine.FLAGS + 92:
                struct.pack_into("<Q", self.engine.memory, 0x24, 17)
            self.engine.write_bytes(address, data)

        self.engine.write = publish
        _, ticket = self.queue_body("save-also-updates-stats", [1])
        result = self.enqueue(ticket)
        self.assertTrue(self.app.state.booster_fifo.advance())
        receipt = self.receipt(ticket)
        self.assertEqual((receipt["queue_state"], receipt["receipt_id"]), ("confirmed", result["receipt_id"]))
        self.assertEqual((self.disk_dp(), self.apply_count()), (1350, 1))
        self.assertEqual(struct.unpack_from("<Q", self.save.read_bytes(), 0x24)[0], 17)

    def test_worker_resumes_legacy_reservation_after_original_browser_closes(self):
        quote = self.client.post(CART + "/quote", json={"packs": [1]}).json()
        legacy = {field: quote[field] for field in ("profile", "version", "total_dp")} | {
            "packs": [1], "idempotency_key": "legacy-browser-closed", "reveal_waiting": True,
        }
        prepared = self.client.post(CART + "/commit", json=legacy)
        self.assertEqual(prepared.status_code, 200, prepared.text)
        earlier = prepared.json()
        self.assertEqual(earlier["persistence"], "queued")
        quote, order = self.queue_body("fifo-waits-for-legacy", [2])
        self.assertTrue(quote["can_queue"], quote)
        next_receipt = self.enqueue(order)
        self.assertEqual(next_receipt["dp_after"], 850)
        self.client.close()

        monitor, reopened, client = self.reopen()
        fifo = reopened.state.booster_fifo
        fifo.advance()
        self.assertEqual(self.engine.writes, [])
        self.assertEqual(self.save.read_bytes(), self.initial)

        self.engine.screen = MAIN_MENU
        with patch("booster_opening.DRAW.choices", side_effect=AssertionError("A legacy order redrew")):
            for _ in range(4):
                fifo.advance()
                if self.apply_count() == 2:
                    break
        self.assertEqual((self.disk_dp(), self.memory_dp(), self.apply_count()), (850, 850, 2))
        saved = self.receipt(order, client)
        self.assertEqual((saved["persistence"], saved["receipt_id"]), ("save", next_receipt["receipt_id"]))
        published = [event["payload"]["booster_opening"] for event in reversed(monitor.store.events())]
        self.assertEqual([receipt["receipt_id"] for receipt in published],
                         [earlier["receipt_id"], next_receipt["receipt_id"]])
        self.assertEqual([receipt["dp_after"] for receipt in published], [1350, 850])


if __name__ == "__main__":
    unittest.main()
