"""Read the public HUD of an offline Link Evolution duel from a verified session."""

from dataclasses import dataclass
import struct
import time

from game_session import SessionError, open_session
from save_reader import CARD_CAPACITY, DECK_OFFSET, DECK_SLOT_COUNT, DECK_SLOT_SIZE, parse_deck_slot
from save_slots import GameRunning, SaveWriteConflict, verify_game_closed


# Lotd LE v2 NativeScript layout for the Steam build verified by open_session.
# The life-point encoding and player stride were also checked against that build.
DUEL_SCREEN = 11
CAMPAIGN_FLAG = 0xC8D1D8
CAMPAIGN_DUEL = 0xC8D1E0
CAMPAIGN_DECK = 0xC8D1F4
CHALLENGE_FLAG = 0xC8D1E5
NETWORK_FLAG = 0xC8D1E6
TAG_FLAG = 0xC8D35D
CONTROLLERS = 0xC8D218
AVATARS = 0xC8D1F8
PLAYER_DECKS = 0xC8D208
PLAYER_INFO = 0x3497C40
PLAYER_STRIDE = 0xD94
LP_KEY = 0x3330280
TURN_OWNER = 0x349B3B8
TURN_COUNT = 0x349B3C0


@dataclass(frozen=True)
class GameDuelSample:
    player_lp: int
    opponent_lp: int
    turn: int | None
    turn_owner: str | None
    mode: str
    opponent_id: int | None
    source: str = "game_native"
    campaign_duel_id: int | None = None
    player_avatar_id: int | None = None
    player_deck_slot: int | None = None
    player_deck: dict | None = None
    story_deck: bool = False


def _offline_duel(session):
    if session.screen_state() != DUEL_SCREEN:
        return None
    base = session.base
    if session.number(base + NETWORK_FLAG, "<B") or session.number(base + TAG_FLAG, "<B"):
        return None
    mode = (session.number(base + CAMPAIGN_FLAG, "<B"), session.number(base + CHALLENGE_FLAG, "<B"))
    if mode not in ((1, 0), (0, 1)):
        return None
    controllers = struct.unpack("<2i", session.read(base + CONTROLLERS, 8))
    if controllers not in ((0, 1), (1, 0)):
        return None
    return ("campaign" if mode[0] else "challenge", controllers.index(0))


def _hud_values(session, mode, human):
    base = session.base
    rival = 1 - human
    key = session.number(base + LP_KEY, "<H")
    player_lp = session.number(base + PLAYER_INFO + human * PLAYER_STRIDE, "<I") ^ key
    opponent_lp = session.number(base + PLAYER_INFO + rival * PLAYER_STRIDE, "<I") ^ key
    campaign_duel = player_avatar = None
    if mode == "campaign":
        campaign_duel = session.number(base + CAMPAIGN_DUEL, "<i")
        player_avatar = session.number(base + AVATARS + 4 * human, "<i")
    return (
        player_lp,
        opponent_lp,
        session.number(base + TURN_COUNT, "<i"),
        session.number(base + TURN_OWNER, "<i"),
        session.number(base + AVATARS + 4 * rival, "<i"),
        campaign_duel,
        player_avatar,
    )


def _deck_selection(session, mode, human):
    offset = CAMPAIGN_DECK if mode == "campaign" else PLAYER_DECKS + 4 * human
    try:
        return session.number(session.base + offset, "<i")
    except (OSError, struct.error):
        return None


def _live_deck(session, index, mode, human):
    if index is None or not 0 <= index < DECK_SLOT_COUNT:
        return None
    try:
        data, _ = session.addresses()
        address = data + DECK_OFFSET + index * DECK_SLOT_SIZE
        block = session.read(address, DECK_SLOT_SIZE)
        if (len(block) != DECK_SLOT_SIZE or session.addresses()[0] != data
                or block != session.read(address, DECK_SLOT_SIZE)
                or index != _deck_selection(session, mode, human)):
            return None
        deck = parse_deck_slot(block, index + 1)
    except (OSError, struct.error):
        return None
    if not deck or not deck["main"] or any(
        deck[f"{part}_count"] != len(deck[part]) or any(not 0 < card < CARD_CAPACITY for card in deck[part])
        for part in ("main", "extra", "side")
    ):
        return None
    return deck


def sample_game_duel(session) -> GameDuelSample | None:
    """Use two coherent observations and reject transitions out of the offline duel."""
    if session is None:
        return None
    try:
        context = _offline_duel(session)
        if context is None:
            return None
        mode, human = context
        values = _hud_values(session, mode, human)
        if _offline_duel(session) != context or _hud_values(session, mode, human) != values:
            return None
        selection = _deck_selection(session, mode, human)
        deck = _live_deck(session, selection, mode, human)
        if _deck_selection(session, mode, human) != selection:
            selection = deck = None
        if _offline_duel(session) != context:
            return None
    except (OSError, struct.error):
        return None

    player_lp, opponent_lp, raw_turn, owner, opponent_id, campaign_duel, player_avatar = values
    if max(player_lp, opponent_lp) >= 0x80000000:
        return None
    return GameDuelSample(
        player_lp=player_lp,
        opponent_lp=opponent_lp,
        turn=raw_turn + 1 if raw_turn >= 0 else None,
        turn_owner=("player" if owner == human else "opponent") if owner in (0, 1) else None,
        mode=mode,
        opponent_id=opponent_id if opponent_id >= 0 else None,
        campaign_duel_id=campaign_duel if campaign_duel is not None and campaign_duel > 0 else None,
        player_avatar_id=player_avatar if player_avatar is not None and player_avatar >= 0 else None,
        player_deck_slot=selection + 1 if selection is not None and 0 <= selection < DECK_SLOT_COUNT else None,
        player_deck=deck,
        story_deck=(mode == "campaign" and selection == -1),
    )


class GameDuelReader:
    """Reuse the discovered PID and validate the executable on each read-only open."""

    def __init__(self):
        self.pid = None
        self.next_search = 0
        self.outside_duel = False

    def __call__(self, save, game_dir) -> GameDuelSample | None:
        self.outside_duel = False
        if game_dir is None:
            return None
        if self.pid is None:
            stamp = time.monotonic()
            if stamp < self.next_search:
                return None
            self.next_search = stamp + 2
            try:
                verify_game_closed()
                self.outside_duel = True
            except GameRunning as running:
                self.pid = running.pid
            except SaveWriteConflict:
                return None
        if self.pid is None:
            return None
        try:
            with open_session(self.pid, save, game_dir, writable=False) as session:
                sample = sample_game_duel(session)
                if sample is None:
                    screen = session.screen_state()
                    self.outside_duel = screen != DUEL_SCREEN and session.screen_state() == screen
                return sample
        except (SessionError, OSError):
            self.pid = None
            return None
