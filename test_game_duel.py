from contextlib import contextmanager
import struct
import unittest
from unittest.mock import patch

import game_duel as duel
from game_session import SessionError
from save_reader import DECK_OFFSET, DECK_SLOT_SIZE
from save_slots import GameRunning, SaveWriteConflict


class OfflineSession:
    base = 0x180000000
    save_data_offset = 0x40000000

    def __init__(self):
        self.screen = duel.DUEL_SCREEN
        self.values = {}
        self.reads = []
        self.set(duel.NETWORK_FLAG, "<B", 0)
        self.set(duel.TAG_FLAG, "<B", 0)
        self.set(duel.CAMPAIGN_FLAG, "<B", 1)
        self.set(duel.CAMPAIGN_DUEL, "<i", 79)
        self.set(duel.CHALLENGE_FLAG, "<B", 0)
        self.set(duel.CONTROLLERS, "<2i", 0, 1)
        key = 0xE8B1
        self.set(duel.LP_KEY, "<H", key)
        self.set(duel.PLAYER_INFO, "<I", 7250 ^ key)
        self.set(duel.PLAYER_INFO + 0xD94, "<I", 6300 ^ key)
        self.set(duel.TURN_COUNT, "<i", 3)
        self.set(duel.TURN_OWNER, "<i", 1)
        self.set(duel.AVATARS, "<i", 33)
        self.set(duel.AVATARS + 4, "<i", 57)

    def set(self, offset, fmt, *values):
        self.values[offset] = struct.pack(fmt, *values)

    def screen_state(self):
        return self.screen

    def addresses(self):
        return self.base + self.save_data_offset, None

    def set_deck(self, index, cards):
        block = bytearray(DECK_SLOT_SIZE)
        block[:8] = "Deck".encode("utf-16-le")
        struct.pack_into("<H", block, 0x42, len(cards))
        struct.pack_into(f"<{len(cards)}H", block, 0x48, *cards)
        block[0x12C] = 1
        self.values[self.save_data_offset + DECK_OFFSET + index * DECK_SLOT_SIZE] = bytes(block)

    def number(self, address, fmt):
        return struct.unpack(fmt, self.read(address, struct.calcsize(fmt)))[0]

    def read(self, address, size):
        offset = address - self.base
        self.reads.append(offset)
        data = self.values.get(offset)
        if data is None or len(data) != size:
            raise OSError("Unavailable in mocked game")
        return data


class GameDuelTests(unittest.TestCase):
    def test_campaign_decodes_public_values_for_both_sides(self):
        session = OfflineSession()
        self.assertEqual(duel.sample_game_duel(session), duel.GameDuelSample(
            player_lp=7250, opponent_lp=6300, turn=4, turn_owner="opponent",
            mode="campaign", opponent_id=57, campaign_duel_id=79, player_avatar_id=33,
        ))

    def test_challenge_maps_life_points_and_turn_to_human_controller(self):
        session = OfflineSession()
        session.set(duel.CAMPAIGN_FLAG, "<B", 0)
        session.set(duel.CHALLENGE_FLAG, "<B", 1)
        session.set(duel.CONTROLLERS, "<2i", 1, 0)
        self.assertEqual(duel.sample_game_duel(session), duel.GameDuelSample(
            player_lp=6300, opponent_lp=7250, turn=4, turn_owner="player",
            mode="challenge", opponent_id=33,
        ))
        self.assertNotIn(duel.CAMPAIGN_DUEL, session.reads)
        self.assertNotIn(duel.AVATARS + 4, session.reads)

    def test_ineligible_duels_never_read_hud(self):
        invalid_fields = (
            (duel.NETWORK_FLAG, "<B", 1), (duel.TAG_FLAG, "<B", 1),
            (duel.CHALLENGE_FLAG, "<B", 1), (duel.CAMPAIGN_FLAG, "<B", 0),
            (duel.CONTROLLERS, "<2i", 1, 1),
        )
        for offset, fmt, *values in invalid_fields:
            with self.subTest(offset=offset):
                session = OfflineSession()
                session.set(offset, fmt, *values)
                self.assertIsNone(duel.sample_game_duel(session))
                self.assertNotIn(duel.PLAYER_INFO, session.reads)
        session = OfflineSession()
        session.screen = 8
        self.assertIsNone(duel.sample_game_duel(session))
        self.assertEqual(session.reads, [])

    def test_disappearing_session_and_unstable_values_are_omitted(self):
        session = OfflineSession()
        del session.values[duel.LP_KEY]
        self.assertIsNone(duel.sample_game_duel(session))
        session = OfflineSession()
        with patch.object(session, "screen_state", side_effect=[duel.DUEL_SCREEN, 8]):
            self.assertIsNone(duel.sample_game_duel(session))
        session = OfflineSession()
        original = session.number
        with patch.object(session, "number", side_effect=original) as read_number:
            def changing_turn(address, fmt):
                if address == session.base + duel.TURN_COUNT:
                    return len(session.reads)
                return original(address, fmt)

            read_number.side_effect = changing_turn
            self.assertIsNone(duel.sample_game_duel(session))

    def test_reader_reuses_pid_and_closes_every_read_only_session(self):
        session = OfflineSession()
        closed = []

        @contextmanager
        def fixture(pid, save, directory, *, writable):
            self.assertEqual((pid, save, directory, writable), (123, "fixture-save", "fixture-game", False))
            try:
                yield session
            finally:
                closed.append(True)

        reader = duel.GameDuelReader()
        with patch.object(duel, "verify_game_closed", side_effect=GameRunning("running", 123)) as find_pid:
            with patch.object(duel, "open_session", fixture):
                self.assertIsNotNone(reader("fixture-save", "fixture-game"))
                self.assertIsNotNone(reader("fixture-save", "fixture-game"))
        self.assertEqual(closed, [True, True])
        find_pid.assert_called_once()

    def test_unverified_or_missing_game_returns_no_data(self):
        reader = duel.GameDuelReader()
        self.assertIsNone(reader("fixture-save", None))
        with patch.object(duel, "verify_game_closed", side_effect=SaveWriteConflict("unknown")):
            self.assertIsNone(reader("fixture-save", "fixture-game"))
        reader.pid = 123
        with patch.object(duel, "open_session", side_effect=SessionError("incompatible")):
            self.assertIsNone(reader("fixture-save", "fixture-game"))
        self.assertIsNone(reader.pid)

    def test_unknown_context_does_not_hide_valid_hud(self):
        session = OfflineSession()
        session.set(duel.AVATARS, "<i", -1)
        session.set(duel.CAMPAIGN_DUEL, "<i", -1)
        session.set(duel.AVATARS + 4, "<i", -1)
        sample = duel.sample_game_duel(session)
        self.assertEqual(sample.player_lp, 7250)
        self.assertIsNone(sample.campaign_duel_id)
        self.assertIsNone(sample.player_avatar_id)
        self.assertIsNone(sample.opponent_id)

    def test_campaign_reads_its_selection_and_copies_the_live_slot(self):
        session = OfflineSession()
        session.set(duel.CAMPAIGN_DECK, "<i", 0)
        session.set(duel.PLAYER_DECKS, "<i", 5)
        session.set_deck(0, [422, 422, 548])
        sample = duel.sample_game_duel(session)
        self.assertEqual((sample.player_deck_slot, sample.player_deck["main"]), (1, [422, 422, 548]))
        self.assertFalse(sample.story_deck)
        self.assertNotIn(duel.PLAYER_DECKS, session.reads)
        session.set(duel.CAMPAIGN_DECK, "<i", -1)
        story = duel.sample_game_duel(session)
        self.assertTrue(story.story_deck)
        self.assertIsNone(story.player_deck)
        session.set(duel.CAMPAIGN_DECK, "<i", 32)
        self.assertIsNone(duel.sample_game_duel(session).player_deck_slot)

    def test_challenge_reads_only_the_human_deck_and_omits_inconsistent_blocks(self):
        session = OfflineSession()
        session.set(duel.CAMPAIGN_FLAG, "<B", 0)
        session.set(duel.CHALLENGE_FLAG, "<B", 1)
        session.set(duel.CONTROLLERS, "<2i", 1, 0)
        session.set(duel.PLAYER_DECKS, "<i", 3)
        session.set(duel.PLAYER_DECKS + 4, "<i", 31)
        session.set_deck(31, [422])
        sample = duel.sample_game_duel(session)
        self.assertEqual((sample.player_deck_slot, sample.player_deck["main"]), (32, [422]))
        self.assertNotIn(duel.PLAYER_DECKS, session.reads)
        session.set_deck(31, [0])
        self.assertIsNone(duel.sample_game_duel(session).player_deck)
        session.set_deck(31, [422])
        with patch.object(session, "addresses", side_effect=[(session.base + session.save_data_offset, None), (0, None)]):
            unstable = duel.sample_game_duel(session)
        self.assertIsNone(unstable.player_deck)
        self.assertEqual(unstable.player_lp, 6300)


if __name__ == "__main__":
    unittest.main()
