from pathlib import Path
import struct
import tempfile
from threading import RLock
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from acquisition_odds import ODDS_BUILD, pool_scenario, quantity_odds
from backend import Monitor
from pack_routes import (CHARACTERS, PNG_SIGNATURE, PackArt, completion_samples, pack_progress,
                         pack_projection, quantile, register_pack_routes, target_requirements, unlock_state)
from save_reader import save_crc
from test_backend import fixture


PACK = {"id": 1, "code": "1_1", "name": "Grandpa Muto", "price": 200, "series": "Yu-Gi-Oh!",
        "series_index": 0, "cards": [4007, 4008, 4009], "common_pool": [4007], "rare_pool": [4008, 4009]}


def inventory(counts=None, status="complete"):
    return {"inventory_status": status, "owned": {str(card): count for card, count in (counts or {}).items()}}


class PackProgressTests(unittest.TestCase):
    def test_distinct_cards_and_copy_goals(self):
        pack = PACK | {"cards": [4007, 4007, 4008, 4009]}
        owned = inventory({4007: 3, 4008: 1})
        single = pack_progress(pack, owned, 1, [4008, 4009])
        triple = pack_progress(pack, owned, 3, [4008, 4009])
        self.assertEqual((single["target_copies"], single["owned_copies"], single["completed_cards"]), (3, 2, 2))
        self.assertEqual((triple["target_copies"], triple["owned_copies"], triple["completed_cards"]), (9, 4, 1))
        self.assertEqual((single["missing_targets"], triple["missing_targets"]), (1, 2))
        self.assertEqual((triple["remaining_copies"], triple["remaining_cards"]), (5, 2))

    def test_missing_save_and_partial_inventory(self):
        missing = inventory(status="unavailable")
        self.assertIsNone(pack_progress(PACK, missing, 1)["remaining_cards"])
        self.assertEqual(pack_projection(PACK, missing, 1, "uniform")["reason"], "inventory")
        partial = inventory({4007: 3}, "partial")
        self.assertEqual(pack_progress(PACK, partial, 3)["owned_copies"], 3)
        self.assertEqual(pack_projection(PACK, partial, 3, "uniform")["reason"], "inventory")

    def test_deck_copies_are_independent_of_collection_goal(self):
        targets = target_requirements("4007:3,4007:2,4008:1,4009:4,4010:2", 1)
        self.assertEqual(targets, {4007: 3, 4008: 1, 4010: 2})
        progress = pack_progress(PACK, inventory({4007: 1}), 1, targets)
        self.assertEqual(progress["missing_targets"], 2)
        self.assertEqual(progress["missing_target_copies"], 3)

    def test_flags_cover_every_named_pack_across_both_words(self):
        self.assertEqual(len(CHARACTERS), 33)
        save = {"unlocks": {"shop_pack_bits": [1, 25, 30], "battle_pack_bits": [0, 4]}}
        for pack_id in (1, 25, 30, 34, 36):
            self.assertEqual(unlock_state({"id": pack_id}, save), "unlocked")
        for pack_id in (2, 26, 29, 35, 37):
            self.assertEqual(unlock_state({"id": pack_id}, save), "locked")
        for pack_id in (24, 31, 32, 33, 99):
            self.assertEqual(unlock_state({"id": pack_id}, save), "unknown")
        self.assertEqual(unlock_state(PACK, {}), "unknown")


class PackProjectionTests(unittest.TestCase):
    def test_complete_is_zero(self):
        result = pack_projection(PACK, inventory({4007: 3, 4008: 3, 4009: 3}), 3, "uniform")
        self.assertEqual(result["p50"], {"packs": 0, "dp": 0})
        self.assertEqual(result["p90"], {"packs": 0, "dp": 0})
        self.assertEqual(result["samples"], 0)

    def test_one_price_for_deterministic_last_rare(self):
        owned = inventory({4007: 3, 4008: 3, 4009: 2})
        result = pack_projection(PACK, owned, 3, "no_excess")
        self.assertEqual(result["p50"], {"packs": 1, "dp": 200})
        self.assertEqual(result["p90"], {"packs": 1, "dp": 200})
        self.assertEqual(result["completed_trials"], result["samples"])

    def test_uniform_last_rare_conforms_to_geometric_distribution(self):
        # The chance of drawing the remaining rare in one opening is 1/2.
        owned = ((4007, 3), (4008, 3), (4009, 2))
        results = completion_samples((4007,), (4008, 4009), owned, 3, "uniform", 4096, 30, 333)
        self.assertGreater(results.count(1), 1900)
        self.assertLess(results.count(1), 2200)
        self.assertEqual(quantile(results, 4096, .9, 30, 200), {"packs": 4, "dp": 800})

    def test_common_draws_are_grouped_into_seven_slots(self):
        ids = tuple(range(10))
        owned = tuple((card, 3 if card == 9 else 0) for card in ids)
        self.assertEqual(completion_samples(ids[:9], (9,), owned, 3, "no_excess", 12), (4,) * 12)

    def test_duplicate_entries_and_shared_card_ids(self):
        owned = ((1, 0), (2, 2))
        results = completion_samples((1, 1), (1, 2), owned, 3, "no_excess", 12)
        self.assertEqual(results, (1,) * 12)
        results = completion_samples((1,), (1, 1, 2), owned, 3, "uniform", 4096, 30, 819)
        self.assertGreater(results.count(1), 1200)
        self.assertLess(results.count(1), 1500)

    def test_censored_quantile_reports_horizon_and_repeats_by_seed(self):
        args = ((4007,), (4008, 4009), ((4007, 3), (4008, 3), (4009, 0)), 3, "uniform", 64, 2, 10)
        results = completion_samples(*args)
        completion_samples.cache_clear()
        self.assertEqual(completion_samples(*args), results)
        self.assertEqual(quantile(results, 64, .9, 2, 200),
                         {"packs": None, "dp": None, "more_than_packs": 2, "more_than_dp": 400})


class PackArtTests(unittest.TestCase):
    def test_duo_prefers_neutral_portraits_from_both_sources(self):
        art = PackArt(None)
        art.archive = SimpleNamespace(entries={"pdui/dialog_chars/luna_neutral.png": (40, 6)})
        art.busts = {"leo_neutral.png": (10, 4)}
        self.assertEqual(art.portraits("3_2"), ((10, 4), (40, 6)))
        self.assertEqual(art.describe("3_2"), {"kind": "portraits", "count": 2})

    def test_missing_portrait_uses_correct_wrapper_crop(self):
        art = PackArt(None)
        layout = b"i tk2d 1\nw 500\nh 600\n~\nn wrap_3_2\ns 100 175 100 250\n~"
        art.archive = SimpleNamespace(entries={"pdui/packwrappers.png": (1, 100)}, read=lambda _: layout)
        art.busts = {"leo_neutral.png": (10, 4)}
        self.assertEqual(art.describe("3_2"), {"kind": "wrapper", "ratio": [100, 250],
                                              "size": [500, 240], "position": [25, 50]})
        self.assertIsNone(art.describe("unknown"))


class AcquisitionOddsTests(unittest.TestCase):
    def test_regular_and_rare_slots_both_contribute_to_the_goal(self):
        common = pool_scenario((4007, 4008), 7, 4007, {})
        rare = pool_scenario((4007, 4009), 1, 4007, {})
        result = quantity_odds(common, rare, 1, 2)
        p = common["probability"]
        self.assertEqual(p, rare["probability"])
        self.assertAlmostEqual(result["at_least_one"], 1 - (1 - p) ** 8)
        self.assertAlmostEqual(result["complete"], 1 - (1 - p) ** 8 - 8 * p * (1 - p) ** 7)
        self.assertAlmostEqual(result["upper_complete"], result["complete"])
        more = quantity_odds(common, rare, 2, 2)
        self.assertGreater(more["complete"], result["complete"])
        self.assertGreater(more["upper_complete"], more["complete"])

    def test_save_weights_and_modulus_use_ordered_weighted_positions(self):
        rare = pool_scenario((4007, 4008, 4009), 1, 4007, {"4008": 3})
        self.assertEqual((rare["entries"], rare["capped_entries"], rare["target_entries"]), (3, 1, 1))
        base = (4007,) * 10 + (4008,) + (4009,) * 10
        cap = (4007,) * 10 + (4008, 4009)
        expected = tuple(sum(pool[draw % len(pool)] == 4007 for draw in range(32768)) / 32768 for pool in (base, cap))
        self.assertEqual((rare["probability"], rare["upper_probability"]), expected)
        reversed_rare = pool_scenario((4009, 4008, 4007), 1, 4007, {"4008": 3})
        self.assertLess(reversed_rare["probability"], rare["probability"])
        self.assertEqual(pool_scenario((4007, 4008, 4007), 1, 4007, {})["target_entries"], 2)
        common = pool_scenario((4010,), 7, 4007, {})
        result = quantity_odds(common, rare, 2, 2)
        self.assertAlmostEqual(result["at_least_one"], 1 - (1 - expected[0]) ** 2)
        self.assertAlmostEqual(result["complete"], expected[0] ** 2)
        self.assertAlmostEqual(result["upper_complete"], expected[0] * expected[1])

    def test_rare_tail_is_stable_for_tiny_odds_and_certain_draws(self):
        common = {"slots": 7, "probability": 0.0, "upper_probability": 0.0}
        rare = {"slots": 1, "probability": 1e-8, "upper_probability": 1e-8}
        self.assertAlmostEqual(quantity_odds(common, rare, 3, 3)["complete"] / 1e-24, 1)
        stable = rare | {"probability": 1.0, "upper_probability": 1.0}
        self.assertEqual(quantity_odds(common, stable, 2, 3)["complete"], 0)
        self.assertEqual(quantity_odds(common, stable, 3, 3)["complete"], 1)


class PackApiTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {"collection": {"owned": {"4007": 1, "4009": 2}}, "unlocks": {"shop_pack_bits": [1]}}
        monitor = SimpleNamespace(data=lambda: self.snapshot, lock=RLock(), store=SimpleNamespace(profile="showcase-test"))
        catalog = SimpleNamespace(packs=[PACK | {"id": pack_id} for pack_id in range(1, 8)] + [PACK | {"id": 24}],
                                  starter_owned={4007: 2, 4008: 3}, starter_status="complete", status="available")
        app = FastAPI()
        register_pack_routes(app, monitor, catalog)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_vitrine_detail_and_estimate_use_effective_ownership(self):
        listing = self.client.get("/api/pack-studio?goal=3&targets=4008,4009").json()["items"][0]
        detail = self.client.get("/api/packs/1?goal=3").json()
        self.assertEqual(listing["progress"]["owned_copies"], 8)
        self.assertEqual(listing["progress"]["remaining_cards"], detail["progress"]["remaining_cards"])
        self.assertEqual(listing["progress"]["missing_targets"], 1)
        self.assertEqual(detail["unlock"], "unlocked")
        result = self.client.get("/api/packs/1/projection?goal=3&scenario=no_excess").json()
        self.assertEqual(result["p90"], {"packs": 1, "dp": 200})
        self.snapshot["collection"]["owned"]["4009"] = 3
        self.assertEqual(self.client.get("/api/packs/1/projection?goal=3").json()["p90"]["packs"], 0)

    def test_absence_invalid_models_and_missing_art_are_distinct(self):
        self.snapshot = {}
        self.assertEqual(self.client.get("/api/packs/1?goal=2").status_code, 422)
        self.assertEqual(self.client.get("/api/packs/1/projection?scenario=bogus").status_code, 422)
        self.assertEqual(self.client.get("/api/packs/99").status_code, 404)
        self.assertEqual(self.client.get("/api/packs/1/art").status_code, 404)
        self.assertEqual(self.client.get("/api/packs/1").json()["progress"]["inventory_status"], "unavailable")
        with patch.object(PackArt, "image", return_value=PNG_SIGNATURE):
            response = self.client.get("/api/packs/1/art")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], "image/png")

    def test_hourly_showcase_rotates_only_unlocked_packs_and_preserves_progress(self):
        path = "/api/pack-studio/showcase"
        unlocked = {1, 2, 3, 4, 5, 6}
        self.snapshot["unlocks"]["shop_pack_bits"] = sorted(unlocked)
        with patch("pack_routes.time", return_value=3600.25) as clock:
            response = self.client.get(path)
            first = response.json()
            ids = [pack["id"] for pack in first["items"]]
            self.assertEqual(len(set(ids)), 4)
            self.assertTrue(set(ids) <= unlocked)
            self.assertEqual(first["refresh_in_ms"], 3_599_750)
            self.assertEqual(response.headers["cache-control"], "no-store")

            clock.return_value = 7199
            self.snapshot["collection"]["owned"]["4009"] = 0
            same_hour = self.client.get(path).json()
            self.assertEqual([pack["id"] for pack in same_hour["items"]], ids)
            self.assertLess(same_hour["items"][0]["progress"]["percent"], first["items"][0]["progress"]["percent"])

            clock.return_value = 7200
            second = self.client.get(path).json()
            next_ids = {pack["id"] for pack in second["items"]}
            self.assertEqual(len(next_ids), 4)
            self.assertNotEqual(next_ids, set(ids))
            self.assertTrue(next_ids <= unlocked)
            self.assertEqual(second["refresh_in_ms"], 3_600_000)

            self.snapshot["unlocks"]["shop_pack_bits"] = [1, 2]
            few = [pack["id"] for pack in self.client.get(path).json()["items"]]
            self.assertCountEqual(few, [1, 2])
            clock.return_value = 10_800
            self.assertEqual([pack["id"] for pack in self.client.get(path).json()["items"]], few[::-1])
            self.snapshot["unlocks"] = {}
            self.assertEqual(self.client.get(path).json()["items"], [])
            self.assertEqual(len(self.client.get("/api/pack-studio").json()["items"]), 8)


class PackRecommendationTests(unittest.TestCase):
    url = "/api/pack-studio/recommendation"
    odds_url = "/api/pack-studio/card-odds"
    deficits = "4007:2,4008:2,4010:3"

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.save = root / "test-save.dat"
        self.save.write_bytes(self.signed_save(1_000))
        self.monitor = Monitor(self.save, root / "history.sqlite")
        self.monitor.tick()
        packs = [
            PACK,
            PACK | {"id": 2, "name": "Better coverage", "price": 600, "cards": [4007, 4010],
                    "common_pool": [4007], "rare_pool": [4010]},
            PACK | {"id": 3, "name": "Locked", "price": 100, "cards": [4007, 4008, 4010],
                    "common_pool": [4007, 4008], "rare_pool": [4010]},
            PACK | {"id": 4, "name": "Incomplete pool", "price": 100, "cards": [4007, 4008, 4010],
                    "common_pool": [4007, 4008, 4010], "rare_pool": []},
        ]
        app = FastAPI()
        self.catalog = SimpleNamespace(packs=packs)
        register_pack_routes(app, self.monitor, self.catalog)
        self.client = self.enterContext(TestClient(app))

    @staticmethod
    def signed_save(dp, *, shop=True, cards=None):
        data = fixture(dp=dp, cards=cards)
        struct.pack_into("<I", data, 0x1B58, (1 << 1) | (1 << 2) | (1 << 4))
        struct.pack_into("<I", data, 0x1B6C, 4 if shop else 0)
        struct.pack_into("<I", data, 12, save_crc(data))
        return bytes(data)

    def recommendation(self, **params):
        return self.client.get(self.url, params={"deficits": self.deficits, **params}).json()

    def test_ranks_coverage_among_affordable_unlocked_packs(self):
        result = self.recommendation(budget=900)
        self.assertEqual((result["status"], result["dp"], result["budget_dp"]), ("available", 1_000, 900))
        self.assertEqual(result["recommendation"], {
            "pack_id": 2, "pack_name": "Better coverage", "price": 600, "max_packs": 1,
            "covered_copies": 5, "covered_ids": [4007, 4010],
            "coverage": [{"id": 4007, "quantity": 2}, {"id": 4010, "quantity": 3}],
        })
        result = self.recommendation(budget=599)
        self.assertEqual((result["recommendation"]["pack_id"], result["recommendation"]["max_packs"]), (1, 2))
        result = self.recommendation(budget=199)
        self.assertEqual((result["status"], result["code"]), ("no_match", "no_accessible_pack"))
        self.assertIsNone(result["recommendation"])
        self.assertEqual(self.recommendation(deficits="")["code"], "no_deficits")

    def test_revalidates_save_and_refuses_stale_versions_or_unconfirmed_balance(self):
        previous = self.recommendation()["version"]
        original = self.signed_save(450)
        self.save.write_bytes(original)
        stale = self.recommendation(version=previous)
        self.assertEqual((stale["status"], stale["code"]), ("unavailable", "version_changed"))
        self.assertIsNone(stale["recommendation"])
        result = self.recommendation(budget=1_500)
        self.assertEqual((result["dp"], result["budget_dp"]), (450, 450))
        self.assertEqual(result["recommendation"]["max_packs"], 2)
        self.assertEqual(self.monitor.data()["dp"], 1_000)
        self.assertEqual(self.save.read_bytes(), original)

        self.save.write_bytes(self.signed_save(450, shop=False))
        self.assertEqual(self.recommendation()["code"], "shop_locked")
        self.save.write_bytes(original[:-1])
        self.assertEqual(self.recommendation()["code"], "save_corrupt")
        self.save.unlink()
        self.assertEqual(self.recommendation()["code"], "save_unavailable")

    def test_deficits_have_bounded_quantities_and_count(self):
        for deficits in ("4007,4008:1", "4007:0", "4007:4", "20000:1", "0:1", ",".join(["1:1"] * 91)):
            with self.subTest(deficits=deficits):
                self.assertEqual(self.client.get(self.url, params={"deficits": deficits}).status_code, 422)
        self.assertEqual(self.client.get(self.url, params={"budget": -1}).status_code, 422)
        result = self.recommendation(deficits="4007:1,4007:2")
        self.assertEqual(result["recommendation"]["covered_copies"], 2)
        self.assertEqual(result["recommendation"]["pack_id"], 1)

    def enable_odds_catalog(self):
        self.catalog.cards = dict.fromkeys((4007, 4008, 4009, 4010, 4011), {})
        self.catalog.starter_status = "complete"
        self.catalog.starter_owned = {4009: 3}

    def test_card_odds_use_effective_collection_and_preserve_locked_sources(self):
        self.enable_odds_catalog()
        response = self.client.get(self.odds_url, params={"card_id": 4008, "copies": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        result = response.json()
        self.assertEqual((result["status"], result["dp"], result["owned"], result["copies"]),
                         ("available", 1000, 0, 2))
        self.assertEqual((result["model"]["build_sha256"], result["model"]["base_weight"],
                          result["model"]["official_repeat_weight"], result["model"]["owned_basis"]),
                         (ODDS_BUILD, 10, 1, "raw_save"))
        source, locked, incomplete = result["packs"]
        self.assertEqual((source["unlock"], source["max_affordable"]), ("unlocked", 5))
        self.assertEqual(source["common"]["target_entries"], 0)
        self.assertEqual(source["rare"]["capped_entries"], 0)
        self.assertAlmostEqual(source["one_pack"]["at_least_one"], 16388 / 32768)
        self.assertEqual(source["one_pack"]["complete"], 0)
        self.assertEqual((locked["unlock"], locked["max_affordable"], locked["status"]), ("locked", 0, "available"))
        self.assertEqual((incomplete["status"], incomplete["code"]), ("unavailable", "pools"))
        self.save.write_bytes(self.signed_save(1_000, cards={4009: 3}))
        updated = self.client.get(self.odds_url, params={"card_id": 4008}).json()
        self.assertEqual(updated["packs"][0]["rare"]["capped_entries"], 1)
        self.assertGreater(updated["packs"][0]["one_pack"]["at_least_one"], source["one_pack"]["at_least_one"])
        self.assertEqual(self.client.get(self.odds_url, params={"card_id": 4009}).json()["raw_owned"], 3)

    def test_card_odds_handles_shop_lock_missing_sources_and_partial_inventory(self):
        self.enable_odds_catalog()
        self.save.write_bytes(self.signed_save(300, shop=False))
        stopped = self.client.get(self.odds_url, params={"card_id": 4008}).json()
        self.assertFalse(stopped["shop_open"])
        self.assertEqual(stopped["packs"][0]["max_affordable"], 0)
        self.assertGreater(stopped["packs"][0]["one_pack"]["at_least_one"], 0)
        self.assertEqual(self.client.get(self.odds_url, params={"card_id": 4011}).json()["packs"], [])
        self.assertEqual(self.client.get(self.odds_url, params={"card_id": 4170}).json()["code"], "card_missing")
        self.assertEqual(self.client.get(self.odds_url, params={"card_id": 4009}).json()["packs"][0]["code"],
                         "copies_limit")
        self.catalog.starter_status = "partial"
        partial = self.client.get(self.odds_url, params={"card_id": 4008}).json()
        self.assertEqual(partial["code"], "inventory")
        self.assertIsNone(partial["owned"])
        self.assertNotIn("one_pack", partial["packs"][0])
        self.assertEqual(self.client.get(self.odds_url, params={"card_id": 4008, "copies": 4}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
