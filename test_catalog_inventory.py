import json
import struct
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import Monitor
from catalog_search import CatalogQuery, CatalogSearch
from companion_routes import register_companion_routes
from decks import register_deck_routes, save_crc
from game_data import Catalog, load_functions, load_restrictions, load_starter_inventory, read_cards, read_ydc
from inventory import project_inventory
from save_reader import parse_save
from test_backend import fixture


def ydc(*sections):
    return struct.pack("<Q", 0x648C) + b"".join(
        struct.pack(f"<H{len(section)}H", len(section), *section) for section in sections
    )


def starter_archive():
    names = [f"initial_{deck_id}" for deck_id in range(380, 385)]
    data = bytearray(struct.pack("<Q", len(names)) + bytes(56 * len(names)))
    recipes = {}
    for index, name in enumerate(names):
        deck_id = 380 + index
        struct.pack_into("<6i4q", data, 8 + index * 56, deck_id, deck_id, 0, 0, 0, 0, len(data), 0, 0, 0)
        data.extend(name.encode() + b"\0")
        recipes[f"{name}.ydc"] = ydc([4100], [4101, 4101], [4102]) if not index else ydc([4100], [], [])
    payloads = dict(enumerate(recipes.values()))
    return SimpleNamespace(
        read=lambda _: data,
        members=lambda _: [(name, (index, len(payload))) for index, (name, payload) in enumerate(recipes.items())],
        read_bytes=lambda index, _: payloads[index],
    ), payloads


def catalog_fixture(additional_cards=()):
    rows = [
        # ID, name, kind, attribute, rating, race, scale, ATK, DEF/markers, passcode, tags
        (4100, "Dragão Alfa", 41, 2, 12, 1, 1, 400, 400, 13331639, (1 << 10) | (1 << 4)),
        (4101, "Dragão Alfa", 34, 2, 7, 1, 0, 0, 511, 45676727, 0),
        (4102, "Teia", 43, 5, 3, 23, 0, 230, 0b10100010, 1861629, 1 << 4),
        (4103, "Pote", 13, 8, 0, 30, 0, 0, 0, 55144522, 1 << 2),
        (4104, "Elfa", 0, 1, 4, 18, 0, 80, 200, 15025844, 0),
    ]
    props = bytearray()
    passcodes = bytearray()
    names = bytearray()
    indices = bytearray()
    genres = bytearray()
    description = "Ação geral de teste.\0".encode("utf-16-le")
    for card_id, name, kind, attr, rating, race, scale, attack, defense, code, genre in (*rows, *additional_cards):
        props.extend(struct.pack("<2I", card_id | attack << 14 | defense << 23,
                                 1 | kind << 1 | attr << 7 | rating << 11 | race << 18 | scale << 23))
        passcodes.extend(struct.pack("<I", code))
        indices.extend(struct.pack("<2I", len(names), 0))
        names.extend((name + "\0").encode("utf-16-le"))
        genres.extend(struct.pack("<Q", genre))
    data = {
        "bin/card_prop.bin": props, "bin/card_pass.bin": passcodes, "bin/card_indx_e.bin": indices,
        "bin/card_name_e.bin": names, "bin/card_desc_e.bin": description, "bin/card_genre.bin": genres,
        "bin/pd_limits.bin": struct.pack("<6H", 1, 4103, 1, 4102, 1, 4100),
    }
    archive = SimpleNamespace(read=data.__getitem__)
    catalog = Catalog()
    catalog.cards, card_indices, count = read_cards(archive)
    load_functions(archive, catalog.cards, card_indices, count)
    load_restrictions(archive, catalog.cards)
    catalog.language = "pt"
    catalog.starter_owned = {4100: 2, 4101: 1}
    catalog.starter_status = "complete"
    catalog.packs = [
        {"id": 1, "name": "Pack 1", "cards": [4100, 4101], "rare": [4100], "common_pool": [4101]},
        {"id": 2, "name": "Pack 2", "cards": [4100, 4102], "rare": [4102], "common_pool": [4100]},
    ]
    for pack in catalog.packs:
        for card_id in pack["cards"]:
            catalog.cards[card_id]["packs"].append(pack["id"])
    return catalog


class StarterInventoryTests(unittest.TestCase):
    def test_sections_and_partial_read(self):
        self.assertEqual(read_ydc(ydc([4100], [4101, 4101], [4102])), [(4100,), (4101, 4101), (4102,)])
        with self.assertRaises(ValueError):
            read_ydc(ydc([4100], [], []) + b"\0")
        archive, payloads = starter_archive()
        catalog = catalog_fixture()
        counts, status = load_starter_inventory(archive, catalog.cards)
        self.assertEqual((counts, status), ({4100: 5, 4101: 2, 4102: 1}, "complete"))
        del payloads[1]
        counts, status = load_starter_inventory(archive, catalog.cards)
        self.assertEqual((counts, status), ({4100: 4, 4101: 2, 4102: 1}, "partial"))
        payloads[0] = ydc([4100], [4101, 4999], [4102])
        counts, status = load_starter_inventory(archive, catalog.cards)
        self.assertEqual((counts, status), ({4100: 4, 4101: 1, 4102: 1}, "partial"))

    def test_projection_keeps_raw_counts_and_caps_at_three(self):
        catalog = catalog_fixture()
        raw = {"collection": {"owned": {"4100": 2, "4103": 1}, "distinct": 2, "copies": 3}}
        projected = project_inventory(raw, catalog)
        self.assertEqual(projected, {
            "owned": {"4100": 3, "4101": 1, "4103": 1}, "distinct": 3, "copies": 5,
            "inventory_status": "complete", "total_catalog": 5,
        })
        self.assertEqual(raw["collection"]["owned"], {"4100": 2, "4103": 1})
        self.assertEqual(project_inventory({}, catalog)["inventory_status"], "unavailable")
        catalog.starter_status = "partial"
        self.assertEqual(project_inventory(raw, catalog)["inventory_status"], "partial")

    def test_export_reads_new_save_and_accepts_proven_starter_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save = root / "test.dat"
            snapshot = fixture(cards={card_id: 1 for card_id in range(4100, 4139)})
            struct.pack_into("<I", snapshot, 12, save_crc(snapshot))
            save.write_bytes(snapshot)
            monitor = Monitor(save, root / "test.db")
            monitor.tick()
            catalog = Catalog()
            catalog.cards = {card_id: {"name": str(card_id)} for card_id in range(4100, 4140)}
            catalog.starter_owned = {4139: 1}
            catalog.starter_status = "partial"
            app = FastAPI()

            @app.middleware("http")
            async def host(request, call_next):
                request.state.is_local = True
                return await call_next(request)

            register_deck_routes(app, monitor, catalog)
            expected = list(range(4100, 4140))
            with TestClient(app) as client:
                deck = client.post("/api/records/decks", json={"name": "Teste", "main": expected}).json()
                url = f"/api/save/export/{deck['id']}"
                response = client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(parse_save(response.content)["decks"][0]["main"], expected)
                self.assertEqual(save.read_bytes(), snapshot)
                self.assertNotIn("4139", parse_save(response.content)["collection"]["owned"])
                version = client.get("/api/save/slots").json()["version"]
                with patch("decks.verify_game_closed"), patch("save_slots.verify_game_closed"):
                    applied = client.post(f"/api/save/apply/{deck['id']}", json={"slot": 2, "version": version})
                self.assertEqual(applied.status_code, 200)
                self.assertEqual(parse_save(save.read_bytes())["decks"][0]["main"], expected)
                self.assertEqual(len(list((root / "save-backups").glob("*"))), 1)
                fresh = fixture(cards={card_id: 1 for card_id in range(4101, 4139)})
                struct.pack_into("<I", fresh, 12, save_crc(fresh))
                save.write_bytes(fresh)
                self.assertEqual(client.get(url).status_code, 422)
                self.assertEqual(monitor.data()["collection"]["owned"]["4100"], 1)


class CatalogSearchTests(unittest.TestCase):
    def setUp(self):
        self.catalog = catalog_fixture()
        self.search = CatalogSearch(self.catalog)
        self.inventory = project_inventory({"collection": {"owned": {"4100": 1}}}, self.catalog)

    def find(self, **query):
        return self.search.find(CatalogQuery.model_validate(query), self.inventory, {4102})

    def ids(self, **query):
        return [item["id"] for item in self.find(**query)["items"]]

    def test_restriction_scope_uses_the_installed_game_list(self):
        self.assertEqual(set(self.ids(scope={"restriction": "restricted"})), {4100, 4102, 4103})
        self.assertEqual(self.ids(scope={"restriction": "forbidden"}), [4103])
        self.assertEqual(self.ids(scope={"restriction": "limited"}), [4102])
        self.assertEqual(self.ids(scope={"restriction": "semi-limited"}), [4100])
        self.assertEqual(self.ids(q="elfa", scope={"restriction": "restricted"}), [])
        self.assertTrue(self.find(scope={"restriction": "restricted"})["restrictions_available"])

    def test_first_copy_badges_survive_later_gains_and_many_other_events(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save = root / "test.dat"
            save.write_bytes(fixture(cards={4101: 1, 4102: 2, 4103: 1, 4104: 2}))
            monitor = Monitor(save, root / "test.db")
            monitor.tick()
            stamp = datetime.now(timezone.utc)

            def event(hours, changes):
                at = (stamp - timedelta(hours=hours)).isoformat()
                return monitor.store.profile, at, at, "monitor", json.dumps({"card_changes": changes})

            def gain(card_id, before):
                return {"id": card_id, "before": before, "after": before + 1, "delta": 1}

            with monitor.store.connect() as db:
                db.executemany("INSERT INTO events(profile,detected_at,saved_at,origin,payload) VALUES(?,?,?,?,?)", [
                    event(25, [gain(4104, 0)]), event(2, [gain(4102, 0), gain(4101, 0)]),
                    event(1, [gain(4103, 0), gain(4102, 1), gain(4104, 1)]), *[event(0, [])] * 510,
                ])
            app = FastAPI()
            access = SimpleNamespace(host_type=lambda _: "local", same_origin=lambda _: True)
            register_companion_routes(app, monitor, self.catalog, access)
            register_deck_routes(app, monitor, self.catalog)
            with TestClient(app) as client:
                listing = client.post("/api/catalog/search", json={"facets": {"recently_acquired": True}}).json()
                cards = {item["id"]: item for item in listing["items"]}
                self.assertEqual(set(cards), {4101, 4102, 4103, 4104})
                self.assertIsNone(cards[4101]["new_until"])
                self.assertIsNone(cards[4104]["new_until"])
                self.assertEqual(cards[4103]["new_until"] - cards[4102]["new_until"], 3600)
                self.assertEqual(client.get("/api/cards/4102").json()["new_until"], cards[4102]["new_until"])

    def test_recognizes_hybrids_zero_variables_and_link_arrows(self):
        self.assertEqual(self.ids(q="dragao", facets={
            "subtype": {"values": ["pendulum", "fusion", "effect"], "mode": "all"},
            "section": ["extra"],
        }), [4100])
        self.assertEqual(self.ids(facets={"scale": {"min": 0, "max": 0}, "rank": {"min": 7},
                                          "attack": {"min": 0, "max": 0}, "defense": {"state": "variable"}}), [4101])
        self.assertEqual(self.ids(facets={
            "arrows": {"values": ["top", "bottom-left", "bottom-right"], "mode": "all"},
            "link": {"min": 3, "max": 3}, "defense": {"state": "na"}, "race": ["Cyberse"],
        }), [4102])
        self.assertEqual(self.ids(facets={
            "subtype": {"values": ["pendulum"], "mode": "exclude"}, "type": ["monster"],
        }), [4104, 4102])

    def test_search_modes_precedence_and_stable_pagination(self):
        self.assertEqual(self.ids(q="acao", mode="effect", language="en"), [4100, 4101, 4104, 4103, 4102])
        self.assertEqual(self.ids(q="01861629", mode="passcode"), [4102])
        self.assertEqual(self.ids(q="4102"), [])
        first = self.find(q="dragao", page=1, limit=1)
        second = self.find(q="dragao", page=2, limit=1)
        self.assertEqual((first["total"], first["pages"], first["language"]), (2, 2, "pt"))
        self.assertEqual([first["items"][0]["id"], second["items"][0]["id"]], [4100, 4101])

    def test_sort_orders_cover_name_stars_and_combat_before_pagination(self):
        self.assertEqual(self.ids(sort="name_desc"), [4102, 4103, 4104, 4100, 4101])
        self.assertEqual(self.ids(sort="stars_asc"), [4104, 4101, 4100, 4103, 4102])
        self.assertEqual(self.ids(sort="stars_desc", page=1, limit=2), [4100, 4101])
        self.assertEqual(self.ids(sort="stars_desc", page=2, limit=2), [4104, 4103])
        self.assertEqual(self.ids(sort="attack_desc"), [4100, 4102, 4104, 4101, 4103])
        self.assertEqual(self.ids(sort="defense_desc"), [4100, 4104, 4101, 4103, 4102])
        self.assertEqual(self.ids(sort="stars_desc", exclude_ids=[4100], facets={"type": ["monster"]}),
                         [4101, 4104, 4102])

    def test_sort_group_uses_the_first_applicable_source_without_duplicates(self):
        self.catalog.packs[0].update(name="Zeta", series="Yu-Gi-Oh!", series_index=0)
        self.catalog.packs[1].update(name="Alfa", series="5D's", series_index=2)
        self.search = CatalogSearch(self.catalog)

        def grouped(sort, **query):
            return [(card["id"], card["sort_group"]) for card in self.find(sort=sort, **query)["items"]]

        self.assertEqual(grouped("type"), [(4104, "normal_monster"), (4100, "fusion"), (4101, "xyz"),
                                           (4102, "link"), (4103, "spell")])
        self.assertEqual(grouped("series"), [(4100, "Yu-Gi-Oh!"), (4101, "Yu-Gi-Oh!"), (4102, "5D's"),
                                              (4104, None), (4103, None)])
        self.assertEqual(grouped("pack", limit=3), [(4100, "Alfa"), (4102, "Alfa"), (4101, "Zeta")])
        self.assertEqual(grouped("pack", page=2, limit=3), [(4104, None), (4103, None)])
        self.assertEqual(grouped("series", facets={"pack": ["2"]}), [(4100, "5D's"), (4102, "5D's")])
        self.assertEqual(grouped("pack", scope={"pack": 1}), [(4100, "Zeta"), (4101, "Zeta")])

    def test_type_filter_is_exclusive_and_effect_filter_can_refine_a_type(self):
        self.search = CatalogSearch(catalog_fixture([
            (4105, "Efeito de teste", 1, 1, 4, 18, 0, 100, 100, 12345670, 0),
            (4106, "Fusão de teste", 2, 1, 4, 18, 0, 100, 100, 12345671, 0),
            (4107, "Pêndulo de teste", 25, 1, 4, 18, 2, 100, 100, 12345672, 0),
        ]))
        self.assertEqual(self.search.metadata()["facets"]["type"]["values"],
                         ["monster", "normal_monster", "effect_monster", "fusion", "xyz", "link", "pendulum", "spell"])
        self.assertEqual(self.ids(facets={"type": ["normal_monster"]}), [4104])
        self.assertEqual(self.ids(facets={"type": ["effect_monster"]}), [4105])
        self.assertEqual(self.ids(facets={"type": ["fusion"]}), [4100, 4106])
        self.assertEqual(self.ids(facets={"type": ["fusion"], "monster_effect": ["with_effect"]}), [4100])
        self.assertEqual(self.ids(facets={"type": ["fusion"], "monster_effect": ["without_effect"]}), [4106])
        self.assertEqual(self.ids(facets={"monster_effect": ["without_effect"]}), [4104, 4106, 4107])
        self.assertEqual(self.ids(facets={"type": ["pendulum"]}), [4107])
        self.assertEqual(self.ids(facets={"type": ["fusion"], "subtype": ["pendulum"]}), [4100])

    def test_excluding_editor_cards_filters_before_pagination(self):
        first = self.find(exclude_ids=[4100, 4103, 4100], page=1, limit=2)
        second = self.find(exclude_ids=[4100, 4103, 4100], page=2, limit=2)
        self.assertEqual((first["total"], first["pages"]), (3, 2))
        self.assertEqual([item["id"] for item in first["items"]], [4101, 4104])
        self.assertEqual([item["id"] for item in second["items"]], [4102])
        self.assertEqual(self.ids(scope={"pack": 2}, exclude_ids=[4102]), [4100])

    def test_pack_rarity_goals_ownership_and_restrictions(self):
        self.assertEqual(self.ids(scope={"pack": 1, "goal": 3}, facets={"ownership": ["missing"]}), [4101])
        self.assertEqual(self.ids(scope={"pack": 2}, facets={"rarity": ["rare"], "recently_acquired": True}), [4102])
        self.assertEqual(self.ids(facets={"pack": ["2"], "rarity": ["rare"]}), [4102])
        result = self.find(q="dragao", scope={"pack": 2}, facets={"quantity": {"min": 3}})
        self.assertEqual((result["items"][0]["rarity"], result["items"][0]["owned"]), ("common", 3))
        self.assertEqual(self.ids(facets={"restriction": ["forbidden"], "function": ["draw"]}), [4103])

    def test_route_metadata_validation_and_old_get_query(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save = root / "test.dat"
            save.write_bytes(fixture(cards={4100: 1}))
            monitor = Monitor(save, root / "test.db")
            monitor.tick()
            app = FastAPI()
            access = SimpleNamespace(host_type=lambda _: "local", same_origin=lambda _: True)
            register_companion_routes(app, monitor, self.catalog, access)
            register_deck_routes(app, monitor, self.catalog)
            with TestClient(app) as client:
                meta = client.get("/api/catalog/facets").json()
                self.assertEqual(meta["languages"], ["pt"])
                self.assertTrue(meta["facets"]["subtype"]["multi"])
                self.assertEqual(client.get("/api/catalog?q=4101&ownership=owned").json()["items"][0]["owned"], 1)
                for facets in ({"typo": ["normal"]}, {"level": {"min": 8, "max": 7}},
                               {"attack": {"state": "variable", "min": 0}}):
                    result = client.post("/api/catalog/search", json={"facets": facets})
                    self.assertEqual(result.status_code, 422)
                for excluded in ([False], ["4100"], [0], [4100] * 91):
                    self.assertEqual(client.post("/api/catalog/search", json={"exclude_ids": excluded}).status_code, 422)
                self.assertEqual(client.post("/api/catalog/search", json={"sort": "unknown"}).status_code, 422)
                draft = {"card_id": 4100, "deck": {"name": "", "extra": [4101]}}
                proposal = client.post("/api/suggestions", json=draft)
                self.assertEqual(proposal.status_code, 200)
                self.assertEqual(proposal.json()["deck"]["extra"].count(4101), 1)
                self.assertEqual(client.get("/api/records").json()["decks"], [])
