import struct
import unittest
from types import SimpleNamespace

from duelist_gallery import gallery_detail, gallery_listing, last_defeated
from game_data import Catalog, load_campaign_duels, load_characters, load_duelist_decks, read_ydc
from save_reader import parse_save, save_crc
from test_backend import fixture
from test_campaign_portraits import table, wide


def deck_bytes(header, main=(4100,) * 40, extra=(4101,), side=()):
    return struct.pack("<Q", header) + b"".join(
        struct.pack(f"<H{len(section)}H", len(section), *section) for section in (main, extra, side)
    )


def deck_archive(definitions, payloads):
    deck_data = table("<6i4q", [
        (deck_id, deck_id, 5, 0, owner_id, -1, f"{deck_id}\0".encode(), wide(name), 0, 0)
        for deck_id, owner_id, name in definitions
    ])
    return SimpleNamespace(
        read=lambda _: deck_data,
        members=lambda _: [(f"{key}.ydc", (key, len(value))) for key, value in payloads.items()],
        read_bytes=lambda index, _: payloads[index],
    )


def gallery_catalog():
    characters = table("<6i4q", [
        (17, 5, 91, 0, -1, 0, 0, b"alpha\0", wide("Duelista"), 0),
        (42, 5, -1, 0, -1, 0, 0, b"beta\0", wide("Duelista"), 0),
        (63, 4, 93, 0, -1, 0, 0, b"gamma\0", wide("Gamma"), 0),
        (84, 4, -1, 0, -1, 0, 0, b"unused\0", wide("Espectador"), 0),
    ])
    duels = table("<11i6q", [
        (112, 5, 13, 17, 42, 51, 52, 0, -1, -1, 0, 0, 0, 0, wide("Episódio 13"), wide(""), wide("")),
        (110, 5, 11, 17, 63, 53, 54, 0, -1, -1, 0, 0, 0, 0, wide("Episódio 11"), wide(""), wide("")),
    ])
    definitions = [
        (51, 17, "Alfa 13"), (52, 42, "Beta 13"), (53, 17, "Alfa 11"), (54, 63, "Gamma 11"),
        (91, 17, "Desafio Alfa"), (93, 63, "Desafio Gamma"),
    ]
    payloads = {deck_id: deck_bytes(0x9BD7) for deck_id, _, _ in definitions}
    archive = deck_archive(definitions, payloads)
    archive.read = {
        "main/chardata_e.bin": characters,
        "main/dueldata_e.bin": duels,
        "main/deckdata_e.bin": archive.read(None),
    }.__getitem__
    archive.entries = {"pdui/dialog_chars/beta_neutral.png": (100, 10)}
    archive.busts = {"alpha_neutral.png": (120, 10)}
    catalog = Catalog()
    catalog.status = "available"
    catalog.characters, catalog.character_portraits = load_characters(archive)
    catalog.campaign = load_campaign_duels(archive, catalog.characters)
    catalog.duelist_decks = load_duelist_decks(archive, {4100: {"extra": False}, 4101: {"extra": True}})
    return catalog


def progress_snapshot(*, normal=0, reverse=0, challenge=0, other_challenge=0):
    save = fixture()
    offset = 0x1B78 + 5 * 1208 + 8 + 2 * 24
    struct.pack_into("<3i", save, offset, normal, reverse, 200)
    struct.pack_into("<i", save, 0x1010 + 91 * 4, challenge)
    struct.pack_into("<i", save, 0x1010 + 93 * 4, other_challenge)
    struct.pack_into("<I", save, 12, save_crc(save))
    return parse_save(save)


class GalleryProgressTests(unittest.TestCase):
    def setUp(self):
        self.catalog = gallery_catalog()

    def test_attempts_hide_names_and_leave_decks_locked(self):
        snapshot = progress_snapshot(normal=2, reverse=4, challenge=2, other_challenge=1)
        result = gallery_listing(self.catalog, snapshot)
        self.assertEqual((result["status"], result["progress_status"], result["unlocked"], result["total"]),
                         ("available", "available", 0, 3))
        self.assertEqual([item["id"] for item in result["items"]], [17, 42, 63])
        self.assertEqual(result["items"][0]["portrait"], "/api/campaign/portraits/17")
        self.assertIsNone(result["items"][2]["portrait"])
        for item in result["items"]:
            self.assertIsNone(item["name"])
            self.assertIsNone(item["deck_count"])
            self.assertIsNone(gallery_detail(self.catalog, snapshot, item["id"]))
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 999))
        self.assertEqual(gallery_listing(self.catalog, {})["progress_status"], "unavailable")
        self.assertEqual(gallery_listing(Catalog(), {})["status"], "missing")

    def test_normal_completion_uses_opponent_and_save_slot(self):
        snapshot = progress_snapshot(normal=3)
        result = gallery_listing(self.catalog, snapshot)
        self.assertEqual([item["id"] for item in result["items"] if item["unlocked"]], [42])
        beta = gallery_detail(self.catalog, snapshot, 42)
        self.assertEqual(beta["name"], "Duelista")
        self.assertEqual(beta["decks"][0]["id"], 52)
        evidence = beta["progress"]["evidence"][0]
        self.assertEqual((evidence["mode"], evidence["duel_id"], evidence["slot"], evidence["display_index"]),
                         ("campaign_normal", 112, 2, 13))
        self.assertIsNone(evidence["deck_id"])
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 17))

    def test_opted_in_journal_win_unlocks_only_that_opponent(self):
        snapshot = progress_snapshot()
        result = gallery_listing(self.catalog, snapshot, {42})
        self.assertEqual([item["id"] for item in result["items"] if item["unlocked"]], [42])
        detail = gallery_detail(self.catalog, snapshot, 42, {42})
        self.assertEqual(detail["progress"]["against"]["confirmed_completions"], 0)
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 42))
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 17, {42}))

    def test_reverse_completion_switches_sides_and_counts_a_distinct_played_as_record(self):
        snapshot = progress_snapshot(normal=3, reverse=3)
        alpha = gallery_detail(self.catalog, snapshot, 17)
        beta = gallery_detail(self.catalog, snapshot, 42)
        self.assertEqual(alpha["progress"]["against"]["confirmed_completions"], 1)
        self.assertEqual(alpha["progress"]["played_as"]["confirmed_completions"], 0)
        self.assertEqual(beta["progress"]["against"]["confirmed_completions"], 1)
        self.assertEqual(beta["progress"]["played_as"]["confirmed_completions"], 1)
        for side in ("against", "played_as"):
            self.assertIsNone(beta["progress"][side]["played"])
            self.assertIsNone(beta["progress"][side]["wins"])
            self.assertIsNone(beta["progress"][side]["losses"])
        self.assertEqual({(c["mode"], c["role"]) for c in alpha["decks"][1]["contexts"]},
                         {("campaign_normal", "player"), ("campaign_reverse", "opponent")})
        self.assertIsNone(gallery_detail(self.catalog, progress_snapshot(), 42))
        self.assertIsNone(gallery_detail(self.catalog, progress_snapshot(reverse=3), 42))

    def test_challenge_completion_uses_the_deck_id_and_preserves_multiple_decks(self):
        snapshot = progress_snapshot(challenge=3, other_challenge=3)
        alpha = gallery_detail(self.catalog, snapshot, 17)
        gamma = gallery_detail(self.catalog, snapshot, 63)
        self.assertEqual(alpha["deck_count"], 3)
        self.assertEqual({deck["id"] for deck in alpha["decks"]}, {51, 53, 91})
        self.assertEqual(gamma["series"], [4, 5])
        self.assertEqual(gamma["progress"]["source"], "save")
        self.assertEqual(gamma["progress"]["evidence"][0]["deck_id"], 93)
        self.assertEqual(gamma["progress"]["evidence"][0]["mode"], "challenge")
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 42))

    def test_card_search_lists_only_matching_decks_for_revealed_duelists(self):
        self.catalog.cards = {4100: {"name": "Dragão Branco"}, 4101: {"name": "Exódia, o Proibido"},
                              4102: {"name": "Exodia Necross"}}
        decks = self.catalog.duelist_decks
        for deck in decks.values():
            deck.update(main=[4100], extra=[], side=[])
        decks[53]["main"] = [4100, 4101, 4101]
        decks[91]["side"] = [4101]
        decks[52]["extra"] = [4101]
        decks[93]["main"] = [4102]
        snapshot = progress_snapshot(challenge=3, other_challenge=3)

        result = gallery_listing(self.catalog, snapshot, query=" EXODIA ")
        self.assertEqual((result["unlocked"], result["total"]), (2, 3))
        self.assertEqual([item["id"] for item in result["items"]], [17, 63])
        self.assertEqual(result["items"][0]["matching_decks"],
                         [{"id": 53, "name": "Alfa 11"}, {"id": 91, "name": "Desafio Alfa"}])
        self.assertEqual(result["items"][1]["matching_decks"], [{"id": 93, "name": "Desafio Gamma"}])

        result = gallery_listing(self.catalog, snapshot, {42}, query="exodia, o proibido", by="card")
        self.assertEqual([item["id"] for item in result["items"]], [17, 42])
        self.assertEqual(result["items"][1]["matching_decks"], [{"id": 52, "name": "Beta 13"}])
        self.assertEqual(gallery_listing(self.catalog, snapshot, query="duelista", by="card")["items"], [])
        named, = gallery_listing(self.catalog, snapshot, query="duelista", by="duelist")["items"]
        self.assertEqual(named["id"], 17)
        self.assertNotIn("matching_decks", named)

    def test_mismatched_challenge_deck_owner_cannot_unlock_the_character(self):
        self.catalog.duelist_decks[91]["owner_id"] = 42
        snapshot = progress_snapshot(challenge=3)
        self.assertEqual(gallery_listing(self.catalog, snapshot)["status"], "partial")
        self.assertIsNone(gallery_detail(self.catalog, snapshot, 17))

    def test_most_recent_defeat_relies_on_attributed_wins_in_either_source(self):
        snapshot = progress_snapshot(normal=3, reverse=3, challenge=3)
        event = {"saved_at": "2026-11-27T12:00:00+00:00", "payload": {
            "duel_delta": {"wins": 1}, "campaign_changes": [{
                "series": "VRAINS", "index": 2, "before": {"state": 3, "reverse_state": 1},
                "after": {"state": 3, "reverse_state": 3},
            }],
        }}
        tracked = {"opponent_id": 42, "finished_at": "2026-11-27T13:00:00+00:00"}
        self.assertEqual(last_defeated(self.catalog, snapshot, [event], tracked)["id"], 42)
        tracked["finished_at"] = "2026-11-27T11:00:00+00:00"
        self.assertEqual(last_defeated(self.catalog, snapshot, [event], tracked), {
            "id": 17, "name": "Duelista", "portrait": "/api/campaign/portraits/17",
        })
        event["payload"]["campaign_changes"] = []
        event["payload"]["other_changes"] = {"unlocks": {"before": {}, "after": {"challenge_states": {"91": 3}}}}
        self.assertEqual(last_defeated(self.catalog, snapshot, [event])["id"], 17)

    def test_most_recent_defeat_rejects_unknown_order_and_unconfirmed_progress(self):
        snapshot = progress_snapshot(normal=3, reverse=3)
        snapshot["last_played"] = {"series_index": 5, "duel_index": 2}
        ambiguous = {"saved_at": "2026-11-27T12:00:00+00:00", "payload": {
            "duel_delta": {"wins": 2}, "campaign_changes": [{
                "series": "VRAINS", "index": 2, "before": {"state": 1, "reverse_state": 1},
                "after": {"state": 3, "reverse_state": 3},
            }],
        }}
        self.assertIsNone(last_defeated(self.catalog, snapshot, []))
        self.assertIsNone(last_defeated(self.catalog, snapshot, [ambiguous]))
        ambiguous["payload"]["duel_delta"]["wins"] = 0
        ambiguous["payload"]["campaign_changes"][0]["after"]["reverse_state"] = 1
        self.assertIsNone(last_defeated(self.catalog, snapshot, [ambiguous]))


class DuelistDeckTests(unittest.TestCase):
    def test_catalog_validates_header_size_card_ids_and_sections(self):
        payloads = {
            1: deck_bytes(0x9BD7),
            2: deck_bytes(0x5823),
            3: deck_bytes(0x9BD7) + b"\0",
            4: deck_bytes(0x9BD7, main=(4999,) * 40),
            5: deck_bytes(0x9BD7, main=(4101,) * 40),
            6: deck_bytes(0x9BD7, main=(4100,) * 61),
            7: deck_bytes(0x9BD7, main=(4100,) * 39),
            8: deck_bytes(0x9BD7, extra=(4100,)),
            9: deck_bytes(0x9BD7)[:-1],
        }
        archive = deck_archive([(deck_id, 5, f"Deck {deck_id}") for deck_id in payloads], payloads)
        decks = load_duelist_decks(archive, {4100: {"extra": False}, 4101: {"extra": True}})
        self.assertEqual((decks[1]["main"], decks[1]["extra"], decks[1]["side"]), ((4100,) * 40, (4101,), ()))
        self.assertEqual(decks[1]["status"], "available")
        for deck_id in range(2, 10):
            with self.subTest(deck_id=deck_id):
                deck = decks[deck_id]
                self.assertEqual((deck["status"], deck["main"], deck["extra"], deck["side"]),
                                 ("unavailable", None, None, None))
        with self.assertRaises(ValueError):
            read_ydc(payloads[1])
