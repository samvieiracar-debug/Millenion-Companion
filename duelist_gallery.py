"""Project the game's duelist catalog and confirmed progress for one save."""

from collections import Counter, defaultdict

from catalog_search import search_key
from save_reader import SERIES


COMPLETE = 3
CHALLENGE_SLOTS = range(700)
NORMAL = "campaign_normal"
REVERSE = "campaign_reverse"
CHALLENGE = "challenge"
OPPONENT = "opponent"
PLAYED_AS = "played_as"
SERIES_INDEX = {name: index for index, (name, _) in enumerate(SERIES)}
DECK_SECTIONS = ("main", "extra", "side")


def _deck_cards(deck):
    return (card_id for section in DECK_SECTIONS for card_id in (deck.get(section) or ()))


def build_gallery(catalog):
    characters = getattr(catalog, "characters", {})
    campaign = getattr(catalog, "campaign", {})
    portraits = getattr(catalog, "character_portraits", {})
    definitions = getattr(catalog, "duelist_decks", {})
    contexts = defaultdict(list)
    incomplete = not campaign or not any(campaign.values())

    for series, episodes in campaign.items():
        for slot, episode in episodes.items():
            position = {
                "series": series, "slot": slot, "episode": episode["name"],
                "duel_id": episode["duel_id"], "display_index": episode["display_index"],
            }
            sides = (
                ("protagonist", "player", OPPONENT),
                ("opponent", OPPONENT, PLAYED_AS),
            )
            for side, normal_role, reverse_role in sides:
                character_id = episode[f"{side}_id"]
                if character_id not in characters or not characters[character_id]["name"]:
                    incomplete = True
                    continue
                deck_id = episode[f"{side}_deck_id"]
                contexts[character_id].extend([
                    {**position, "deck_id": deck_id, "mode": NORMAL, "role": normal_role},
                    {**position, "deck_id": deck_id, "mode": REVERSE, "role": reverse_role},
                ])

    challenge_ids = Counter(character["challenge_deck_id"] for character in characters.values())
    for character_id, character in characters.items():
        deck_id = character["challenge_deck_id"]
        if deck_id == -1:
            continue
        deck = definitions.get(deck_id)
        if (deck_id not in CHALLENGE_SLOTS or challenge_ids[deck_id] != 1
                or not character["name"] or (deck and deck["owner_id"] != character_id)):
            incomplete = True
            continue
        contexts[character_id].append({
            "series": character["series"], "slot": None, "episode": None,
            "duel_id": None, "display_index": None, "deck_id": deck_id,
            "mode": CHALLENGE, "role": OPPONENT,
        })

    items = {}
    for character_id, references in sorted(contexts.items()):
        character = characters[character_id]
        series = {character["series"]} | {ref["series"] for ref in references}
        related_decks = {}
        for reference in references:
            deck_id = reference["deck_id"]
            if deck_id < 0:
                incomplete = True
                continue
            if deck_id not in related_decks:
                definition = definitions.get(deck_id)
                if not definition or definition["owner_id"] != character_id:
                    definition = {
                        "id": deck_id, "name": f"Deck {deck_id}", "status": "unavailable",
                        "main": None, "extra": None, "side": None,
                    }
                incomplete |= definition["status"] != "available"
                related_decks[deck_id] = {key: value for key, value in definition.items() if key != "owner_id"}
                related_decks[deck_id]["contexts"] = []
            related_decks[deck_id]["contexts"].append({
                key: value for key, value in reference.items() if key != "deck_id"
            })
        items[character_id] = {
            "id": character_id,
            "name": character["name"],
            "portrait": f"/api/campaign/portraits/{character_id}" if character_id in portraits else None,
            "series": sorted(index for index in series if 0 <= index < len(SERIES)),
            "decks": list(related_decks.values()),
            "references": references,
        }

    status = "partial" if incomplete else "available"
    if not items:
        status = "missing" if getattr(catalog, "status", "missing") == "missing" else "unavailable"
    cards = getattr(catalog, "cards", {})
    used_cards = {card_id for item in items.values() for deck in item["decks"]
                  if deck["status"] == "available" for card_id in _deck_cards(deck)}
    card_names = {card_id: search_key(cards[card_id]["name"]) for card_id in used_cards if card_id in cards}
    return {"status": status, "items": items, "card_names": card_names}


def _completion_keys(snapshot):
    snapshot = snapshot or {}
    campaign = snapshot.get("campaign")
    challenges = snapshot.get("unlocks", {}).get("challenge_states")
    if campaign is None and challenges is None:
        return None
    completions = {
        (CHALLENGE, str(deck_id)) for deck_id, state in (challenges or {}).items() if state == COMPLETE
    }
    for series_index, series in enumerate(campaign or []):
        for duel in series["duels"]:
            if duel.get("state") == COMPLETE:
                completions.add((NORMAL, series_index, duel["index"]))
            if duel.get("reverse_state") == COMPLETE:
                completions.add((REVERSE, series_index, duel["index"]))
    return completions


def _completed_contexts(character, completions):
    if not completions:
        return []
    evidence = []
    for context in character["references"]:
        if context["role"] not in (OPPONENT, PLAYED_AS):
            continue
        mode = context["mode"]
        if _context_key(context) in completions:
            # A campaign save marks the episode and side, independent of the deck used.
            evidence.append({**context, "deck_id": context["deck_id"] if mode == CHALLENGE else None})
    return evidence


def _context_key(context):
    mode = context["mode"]
    if mode == CHALLENGE:
        return (mode, str(context["deck_id"]))
    return (mode, context["series"], context["slot"])


def _new_completions(change):
    for duel in change.get("campaign_changes") or ():
        series = SERIES_INDEX.get(duel.get("series"))
        before, after = duel["before"], duel["after"]
        for mode, key in ((NORMAL, "state"), (REVERSE, "reverse_state")):
            if before.get(key) != COMPLETE and after.get(key) == COMPLETE:
                yield mode, series, duel["index"]
    unlocks = (change.get("other_changes") or {}).get("unlocks", {})
    before = (unlocks.get("before") or {}).get("challenge_states", {})
    after = (unlocks.get("after") or {}).get("challenge_states", {})
    for deck_id, state in after.items():
        if state == COMPLETE and before.get(deck_id) != COMPLETE:
            yield CHALLENGE, str(deck_id)


def last_defeated(catalog, snapshot, save_events, journal_win=None):
    """Select a dated victory whose character is available to the gallery."""
    gallery = (getattr(catalog, "gallery", None) or build_gallery(catalog))["items"]
    journal = gallery.get(journal_win["opponent_id"]) if journal_win else None
    if snapshot and gallery:
        completions = _completion_keys(snapshot) or ()
        opponents = {_context_key(ref): character["id"] for character in gallery.values()
                     for ref in character["references"] if ref["role"] == OPPONENT and _context_key(ref) in completions}
        for event in save_events:
            if journal and event["saved_at"] <= journal_win["finished_at"]:
                continue
            change = event["payload"]
            keys = set(_new_completions(change))
            wins = (change.get("duel_delta") or {}).get("wins", 0)
            # Batches with ambiguous opponents or wins beyond the recorded completions have no known order.
            if wins and wins == len(keys):
                candidates = {opponents.get(key) for key in keys}
                if len(candidates) == 1 and None not in candidates:
                    character = gallery[candidates.pop()]
                    return {key: character[key] for key in ("id", "name", "portrait")}
    return {key: journal[key] for key in ("id", "name", "portrait")} if journal else None


def _summary(character, unlocked):
    return {
        "id": character["id"],
        "name": character["name"] if unlocked else None,
        "portrait": character["portrait"],
        "series": character["series"],
        "unlocked": unlocked,
        "deck_count": len(character["decks"]) if unlocked else None,
    }


def gallery_listing(catalog, snapshot, wins=(), *, query="", by="all"):
    gallery = getattr(catalog, "gallery", None) or build_gallery(catalog)
    completions = _completion_keys(snapshot)
    term = search_key(query)
    card_ids = set()
    if term and by != "duelist":
        names = gallery["card_names"]
        card_ids = ({card_id for card_id, name in names.items() if name == term}
                    or {card_id for card_id, name in names.items() if term in name})
    items = []
    unlocked_count = 0
    for character in gallery["items"].values():
        evidence = _completed_contexts(character, completions)
        unlocked = character["id"] in wins or any(entry["role"] == OPPONENT for entry in evidence)
        unlocked_count += unlocked
        result = _summary(character, unlocked)
        if term:
            if not unlocked:
                continue
            matches = [
                {"id": deck["id"], "name": deck["name"]}
                for deck in character["decks"]
                if card_ids and deck["status"] == "available" and not card_ids.isdisjoint(_deck_cards(deck))
            ]
            if not matches and (by == "card" or term not in search_key(character["name"])):
                continue
            if matches:
                result["matching_decks"] = matches
        items.append(result)
    return {
        "status": gallery["status"],
        "progress_status": "available" if completions is not None or wins else "unavailable",
        "items": items,
        "unlocked": unlocked_count,
        "total": len(gallery["items"]),
    }


def gallery_for_profile(catalog, snapshot, profile, tracker=None, *, query="", by="all"):
    wins = tracker.gallery_win_ids(profile) if tracker is not None else ()
    return gallery_listing(catalog, snapshot, wins, query=query, by=by)


def gallery_detail(catalog, snapshot, character_id, wins=()):
    gallery = getattr(catalog, "gallery", None) or build_gallery(catalog)
    character = gallery["items"].get(character_id)
    if character is None:
        return None
    evidence = _completed_contexts(character, _completion_keys(snapshot))
    against = sum(entry["role"] == OPPONENT for entry in evidence)
    if not against and character_id not in wins:
        return None
    as_player = len(evidence) - against
    unknown = {"played": None, "wins": None, "losses": None}
    return {
        **_summary(character, True),
        "decks": character["decks"],
        "progress": {
            "source": "save",
            "against": {**unknown, "confirmed_completions": against},
            "played_as": {**unknown, "confirmed_completions": as_player},
            "evidence": evidence,
        },
    }
