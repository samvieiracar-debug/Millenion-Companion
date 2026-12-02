"""Shop pack summaries, local artwork and conditional completion estimates."""

from functools import cached_property, lru_cache
from itertools import combinations
from math import ceil, log1p
from random import Random
import re
from threading import Lock
from time import time
from typing import Literal

from fastapi import HTTPException, Query, Response

from acquisition_odds import BASE_WEIGHT, CAPPED_WEIGHT, COPY_CAP, pool_scenario, quantity_odds, scenario_metadata
from game_data import ARCHIVE_ERRORS, PNG_SIGNATURE, GameArchive, portrait_source
from inventory import project_inventory
from save_reader import CARD_CAPACITY, parse_save, read_stable


CHARACTERS = {
    "1_1": ("solomonmuto",), "1_2": ("maivalentine",), "1_3": ("yamibakura",),
    "1_4": ("joeywheeler",), "1_5": ("setokaiba",), "1_6": ("yamiyugi",),
    "2_1": ("alexisrhodes",), "2_2": ("bastionmisawa",), "2_3": ("chazzprinceton",),
    "2_4": ("syrustruesdale",), "2_5": ("jesseanderson",), "2_6": ("jadenyuki",),
    "3_1": ("tetsutrudge",), "3_2": ("leo", "luna"), "3_3": ("akizaizinski",),
    "3_4": ("jackatlas",), "3_5": ("crowhogan",), "3_6": ("yuseifudo",),
    "4_1": ("cathykatherine",), "4_2": ("quinton",), "4_3": ("kitetenjo",),
    "4_4": ("reginaldkastle",), "4_5": ("yumatsukumo",),
    "5_1": ("gogenzaka",), "5_2": ("yuzu",), "5_3": ("shayobsidian",),
    "5_4": ("declanakaba",), "5_5": ("yuya",), "6_1": ("playmaker",),
    "6_2": ("blueangel",), "6_3": ("soulburner",), "6_4": ("varisver1",), "6_5": ("ai",),
}

# Shop flags follow definition IDs through Playmaker. The four added VRAINS
# packs share the next word with the two War of the Giants battle flags.
# https://github.com/yamyi/Yu-Gi-Oh-LOTD-LE-Save-Editor/blob/master/Documentation/SaveFormat.md#shop--battle-pack-unlock-bits
SHOP_BITS = set(range(1, 24)) | set(range(25, 31))
SECOND_WORD_BITS = {34: 0, 35: 3, 36: 4, 37: 5}
SHOP_CONTENT_FLAG = 4
SHOWCASE_SIZE = 4
SHOWCASE_INTERVAL = 3600
PACK_SLOTS = (7, 1)
MODEL_VERSION = "link-evolution-scenario-v1"
PROJECTION_SAMPLES = 2048
PROJECTION_HORIZON = 4096
PROJECTION_SEED = 385
MAX_DECK_DEFICITS = 90
MAX_ESTIMATED_PACKS = 10
Scenario = Literal["uniform", "no_excess"]
Goal = Literal["1", "3"]
ATLAS_NAME = "pdui/packwrappers.png"
ART_HEADERS = {"Cache-Control": "private, max-age=3600"}


def read_atlas(data):
    """Read the sprite layout shipped with the game's shop wrapper texture."""
    width = height = 0
    sprites = {}
    name = None
    for line in data.decode("ascii").splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0] == "w":
            width = int(fields[1])
        elif len(fields) == 2 and fields[0] == "h":
            height = int(fields[1])
        elif len(fields) == 2 and fields[0] == "n":
            name = fields[1]
        elif len(fields) == 5 and fields[0] == "s" and name:
            sprites[name] = tuple(map(int, fields[1:]))
            name = None
    return width, height, sprites


class PackArt:
    def __init__(self, directory, archive=None):
        self.directory = directory
        if archive is not None:
            self.archive = archive

    @cached_property
    def archive(self):
        try:
            return GameArchive(self.directory) if self.directory else None
        except ARCHIVE_ERRORS:
            return None

    @cached_property
    def busts(self):
        return self.archive.busts if self.archive else {}

    @cached_property
    def atlas(self):
        try:
            if self.archive and ATLAS_NAME in self.archive.entries:
                return read_atlas(self.archive.read("pdui/packwrappers.dfymoo"))
        except ARCHIVE_ERRORS:
            pass
        return 0, 0, {}

    def portraits(self, code):
        if not self.archive:
            return ()
        images = []
        for character in CHARACTERS.get(code, ()):
            source = portrait_source(self.archive.entries, self.busts, character)
            if source is None:
                return ()
            images.append(source)
        return tuple(images)

    def describe(self, code):
        portraits = self.portraits(code)
        if portraits:
            return {"kind": "portraits", "count": len(portraits)}
        width, height, sprites = self.atlas
        if sprite := sprites.get(f"wrap_{code}"):
            x, y, w, h = sprite
            if w > 0 and h > 0 and 0 <= x <= width - w and 0 <= y <= height - h:
                return {"kind": "wrapper", "ratio": [w, h], "size": [100 * width / w, 100 * height / h],
                        "position": [100 * x / max(1, width - w), 100 * y / max(1, height - h)]}
        if self.archive and f"packs/reward_wrap_{code}.png" in self.archive.entries:
            return {"kind": "wrapper"}
        return None

    def image(self, code, portrait):
        if not self.archive:
            return None
        images = self.portraits(code)
        if images:
            return self.archive.read_bytes(*images[portrait]) if portrait < len(images) else None
        return self.archive.read(f"packs/reward_wrap_{code}.png") if portrait == 0 else None


def unlock_state(pack, snapshot):
    pack_id = pack["id"]
    flags = snapshot.get("unlocks", {})
    if pack_id in SHOP_BITS:
        bits, bit = flags.get("shop_pack_bits"), pack_id
    elif pack_id in SECOND_WORD_BITS:
        bits, bit = flags.get("battle_pack_bits"), SECOND_WORD_BITS[pack_id]
    else:
        return "unknown"
    return "unknown" if bits is None else ("unlocked" if bit in bits else "locked")


def showcase_pack_ids(unlocked_ids, profile, hour):
    pool = sorted(unlocked_ids)
    if not pool:
        return []
    Random(f"booster-showcase:{profile}").shuffle(pool)
    offset = hour % len(pool)
    if len(pool) <= SHOWCASE_SIZE:
        return pool[offset:] + pool[:offset]
    # Including this hour's anchor and omitting the previous one guarantees a change.
    anchor, previous = pool[offset], pool[offset - 1]
    remaining = [pack_id for pack_id in pool if pack_id not in (anchor, previous)]
    rng = Random(f"booster-showcase:{profile}:{hour}")
    featured = [anchor] + rng.sample(remaining, SHOWCASE_SIZE - 1)
    rng.shuffle(featured)
    return featured


def target_requirements(encoded, default_goal):
    required = {}
    for entry in encoded.split(",")[:160]:
        key, separator, count = entry.partition(":")
        if not (key.isascii() and key.isdecimal() and len(key) <= 5 and int(key) > 0):
            continue
        amount = int(count) if separator and count in {"1", "2", "3"} else default_goal if not separator else 0
        if amount:
            card = int(key)
            required[card] = max(required.get(card, 0), amount)
    return required


def deck_deficits(encoded):
    if not encoded:
        return {}
    entries = encoded.split(",")
    if len(entries) > MAX_DECK_DEFICITS:
        raise ValueError(f"Inclua até {MAX_DECK_DEFICITS} déficits do baralho.")
    deficits = {}
    for entry in entries:
        match = re.fullmatch(r"([0-9]{1,5}):([1-3])", entry)
        if match is None or not 0 < int(match[1]) < CARD_CAPACITY:
            raise ValueError("Informe os déficits no formato ID:quantidade, com uma a três cópias por carta.")
        card_id, amount = map(int, match.groups())
        deficits[card_id] = max(amount, deficits.get(card_id, 0))
    return deficits


def recommend_pack(packs, snapshot, deficits, budget):
    """Count missing copies whose card IDs occur in each available pack pool."""
    return next(iter(ranked_packs(packs, snapshot, deficits, budget)), None)


def ranked_packs(packs, snapshot, deficits, budget):
    candidates = []
    for pack in packs:
        price = pack.get("price")
        if type(price) is not int or not 0 < price <= budget or unlock_state(pack, snapshot) != "unlocked":
            continue
        common, rare = pack.get("common_pool"), pack.get("rare_pool")
        if not common or not rare:
            continue
        pool = set(common).union(rare)
        if not pool.issubset(pack["cards"]):
            continue
        covered = sorted(deficits.keys() & pool)
        if not covered:
            continue
        coverage = [{"id": card_id, "quantity": deficits[card_id]} for card_id in covered]
        candidates.append({
            "pack_id": pack["id"], "pack_name": pack["name"], "price": price, "max_packs": budget // price,
            "covered_copies": sum(deficits[card_id] for card_id in covered), "covered_ids": covered,
            "coverage": coverage,
        })
    return sorted(candidates, key=lambda pack: (-pack["covered_copies"], -len(pack["covered_ids"]),
                                                 pack["price"], pack["pack_id"]))


def acquisition_sources(packs, snapshot, deficits):
    sources = {card_id: [] for card_id in deficits}
    for pack in packs:
        for card_id in sources.keys() & set(pack.get("cards", ())):
            sources[card_id].append({"id": pack["id"], "name": pack["name"], "price": pack.get("price"),
                                     "unlock": unlock_state(pack, snapshot)})
    return [{"id": card_id, "quantity": quantity, "packs": sources[card_id]}
            for card_id, quantity in deficits.items()]


def acquisition_pack_odds(pack, snapshot, inventory, card_id, copies, model):
    price = pack.get("price")
    unlock = unlock_state(pack, snapshot)
    shop_open = bool(snapshot["unlocks"]["content_flags"] & SHOP_CONTENT_FLAG)
    result = {"id": pack["id"], "name": pack["name"], "price": price, "unlock": unlock,
              "status": "unavailable", "max_affordable": (
                  max(0, snapshot["dp"]) // price
                  if shop_open and unlock == "unlocked" and type(price) is int and price > 0 else 0)}
    if inventory["inventory_status"] != "complete":
        return result | {"code": "inventory"}
    owned = inventory["owned"]
    if owned.get(str(card_id), 0) + copies > COPY_CAP:
        return result | {"code": "copies_limit"}
    common, rare = (tuple(pack.get(key, ())) for key in ("common_pool", "rare_pool"))
    if not common or not rare or set(common + rare) != set(pack["cards"]):
        return result | {"code": "pools"}
    raw_owned = snapshot["collection"]["owned"]
    common = pool_scenario(common, model["common_draws"], card_id, raw_owned)
    rare = pool_scenario(rare, model["rare_draws"], card_id, raw_owned)
    return result | {"status": "available", "code": None, "common": common, "rare": rare,
                     "one_pack": quantity_odds(common, rare, 1, copies)}


def estimate_acquisition(packs, ranked, inventory, raw_owned, deficits, budget):
    # Compare whole-deck plans with independently sampled weighted slots.
    from booster_opening import MODEL

    owned = {int(card_id): amount for card_id, amount in inventory["owned"].items()}
    raw_owned = {int(card_id): amount for card_id, amount in raw_owned.items()}
    target = {card_id: min(quantity, COPY_CAP - owned.get(card_id, 0))
              for card_id, quantity in deficits.items()}
    target = {card_id: quantity for card_id, quantity in target.items() if quantity > 0}
    if not target or not ranked or inventory["inventory_status"] != "complete":
        return None

    samples = 512
    prices = {pack["pack_id"]: pack["price"] for pack in ranked}
    pools = {
        pack_id: tuple(tuple(card_id for card_id in packs[pack_id][key]
                             for _ in range(CAPPED_WEIGHT if raw_owned.get(card_id, 0) >= COPY_CAP else BASE_WEIGHT))
                       for key in ("common_pool", "rare_pool"))
        for pack_id in prices
    }
    shortlist = [pack["pack_id"] for pack in ranked[:4]]
    options = [(pack_id,) * min(MAX_ESTIMATED_PACKS, budget // prices[pack_id]) for pack_id in shortlist]
    for left, right in combinations(shortlist, 2):
        left_price, right_price = prices[left], prices[right]
        if left_price + right_price > budget:
            continue
        left_count = min(MAX_ESTIMATED_PACKS // 2, max(1, budget // (2 * left_price)))
        right_count = min(MAX_ESTIMATED_PACKS - left_count, (budget - left_count * left_price) // right_price)
        if not right_count:
            left_count, right_count = 1, min(MAX_ESTIMATED_PACKS - 1, (budget - left_price) // right_price)
        left_count += min(MAX_ESTIMATED_PACKS - left_count - right_count,
                          (budget - left_count * left_price - right_count * right_price) // left_price)
        options.append((left,) * left_count + (right,) * right_count)

    repeat_factor = CAPPED_WEIGHT / BASE_WEIGHT
    target_copies = sum(target.values())
    estimates = []
    for opening in options:
        rng = Random(PROJECTION_SEED)
        gained = completed = 0
        for _ in range(samples):
            credits = {}
            downgraded = set()
            for pack_id in opening:
                reached_limit = set()
                for pool, slots in zip(pools[pack_id], PACK_SLOTS):
                    for _ in range(slots):
                        while True:
                            card_id = rng.choice(pool)
                            if card_id not in downgraded or rng.random() < repeat_factor:
                                break
                        current_credit = credits.get(card_id, 0)
                        count = raw_owned.get(card_id, 0) + current_credit
                        if count < COPY_CAP:
                            credits[card_id] = current_credit + 1
                            if count + 1 == COPY_CAP:
                                reached_limit.add(card_id)
                # The game prepares both pools from the same pre-opening collection.
                downgraded.update(reached_limit)
            matches = sum(min(quantity, credits.get(card_id, 0)) for card_id, quantity in target.items())
            gained += matches
            completed += matches == target_copies
        combinations_by_pack = dict.fromkeys(opening, 0)
        for pack_id in opening:
            combinations_by_pack[pack_id] += 1
        estimates.append({"packs": [{"id": pack_id, "name": packs[pack_id]["name"], "quantity": count}
                                    for pack_id, count in combinations_by_pack.items()],
                          "price": sum(prices[pack_id] for pack_id in opening),
                          "average_copies": gained / samples, "complete_probability": completed / samples})
    return {"samples": samples, "target_copies": target_copies,
            "model": scenario_metadata(MODEL) | {"includes_modulo_bias": False},
            "max_packs": MAX_ESTIMATED_PACKS, "options": sorted(estimates, key=lambda item: (-item["average_copies"], item["price"]))}


def pack_progress(pack, inventory, goal, targets=()):
    ids = set(pack["cards"])
    total = len(ids)
    status = inventory["inventory_status"]
    record = {"goal": goal, "total_cards": total, "target_copies": total * goal,
              "inventory_status": status, "owned_copies": None, "remaining_copies": None,
              "completed_cards": None, "remaining_cards": None, "percent": None,
              "missing_targets": None, "missing_target_copies": None}
    if status == "unavailable" or not total:
        return record
    counts = inventory["owned"]
    owned_copies = sum(min(goal, counts.get(str(card), 0)) for card in ids)
    missing = {card for card in ids if counts.get(str(card), 0) < goal}
    required = targets if isinstance(targets, dict) else dict.fromkeys(targets, goal)
    deficits = [max(0, required[card] - counts.get(str(card), 0)) for card in ids & required.keys()]
    return record | {"owned_copies": owned_copies, "remaining_copies": total * goal - owned_copies,
                     "completed_cards": total - len(missing), "remaining_cards": len(missing),
                     "percent": 100 * owned_copies / (total * goal),
                     "missing_targets": sum(amount > 0 for amount in deficits), "missing_target_copies": sum(deficits)}


@lru_cache(maxsize=32)
def waiting_factors(size):
    return (0.0, *[1 / log1p(-count / size) for count in range(1, size)], 0.0)


def uniform_draws(group, goal, rng, limit):
    """Skip draws outside the remaining targets with a geometric waiting time."""
    active = [goal - count for count in group if count < goal]
    draws = 0
    waiting = waiting_factors(len(group))
    while active:
        gap = waiting[len(active)]
        draws += 1 + (int(log1p(-rng.random()) * gap) if gap else 0)
        if draws > limit:
            return None
        item = rng.randrange(len(active))
        active[item] -= 1
        if not active[item]:
            active[item] = active[-1]
            active.pop()
    return draws


def draws_without_excess(group, goal, rng, limit):
    active = [count for count in group if count < 3]
    missing = sum(max(0, goal - copies) for copies in active)
    draws = 0
    while missing and draws < limit:
        item = rng.randrange(len(active))
        missing -= active[item] < goal
        active[item] += 1
        draws += 1
        if active[item] == 3:
            active[item] = active[-1]
            active.pop()
    return None if missing else draws


def simulate_overlapping(groups, counts, goal, scenario, rng, horizon):
    """Keep shared card counts when pools intersect or contain repeated entries."""
    owned = counts.copy()
    missing = sum(max(0, goal - count) for count in owned.values())
    if not missing:
        return 0
    active = list(groups)
    for opening in range(1, horizon + 1):
        for group, slots in enumerate(PACK_SLOTS):
            for _ in range(slots):
                if scenario == "no_excess":
                    active[group] = tuple(card for card in active[group] if owned[card] < 3)
                if not active[group]:
                    break
                card = rng.choice(active[group])
                missing -= owned[card] < goal
                owned[card] = min(3, owned[card] + 1)
                if not missing:
                    return opening
    return None


@lru_cache(maxsize=128)
def completion_samples(common, rare, owned, goal, scenario, samples=PROJECTION_SAMPLES,
                       horizon=PROJECTION_HORIZON, seed=PROJECTION_SEED):
    groups = (common, rare)
    counts = dict(owned)
    rng = Random(seed)
    if len(set(common + rare)) < len(common) + len(rare):
        results = [simulate_overlapping(groups, counts, goal, scenario, rng, horizon)
                   for _ in range(samples)]
    else:
        draw = uniform_draws if scenario == "uniform" else draws_without_excess
        slot_groups = [(tuple(counts[card] for card in group), slots) for group, slots in zip(groups, PACK_SLOTS)]
        results = []
        for _ in range(samples):
            openings = 0
            for group, slots in slot_groups:
                draws = draw(group, goal, rng, horizon * slots)
                if draws is None:
                    openings = None
                    break
                openings = max(openings, (draws + slots - 1) // slots)
            results.append(openings)
    return tuple(sorted(result for result in results if result is not None))


def quantile(results, samples, percentile, horizon, price):
    rank = ceil(samples * percentile)
    if len(results) < rank:
        return {"packs": None, "dp": None, "more_than_packs": horizon, "more_than_dp": horizon * price}
    packs = results[rank - 1]
    return {"packs": packs, "dp": packs * price}


def pack_projection(pack, inventory, goal, scenario):
    progress = pack_progress(pack, inventory, goal)
    result = {"pack": pack["id"], "goal": goal, "price": pack["price"], "scenario": scenario,
              "model_version": MODEL_VERSION, "inventory_status": progress["inventory_status"],
              "common_slots": PACK_SLOTS[0], "rare_slots": PACK_SLOTS[1], "copy_cap": 3,
              "sampling": "uniform_with_replacement", "excess_policy": "discard" if scenario == "uniform" else "exclude_at_cap",
              "samples": PROJECTION_SAMPLES, "horizon": PROJECTION_HORIZON, "seed": PROJECTION_SEED}
    if progress["remaining_copies"] == 0:
        return result | {"status": "available", "samples": 0, "completed_trials": 0,
                         "p50": {"packs": 0, "dp": 0}, "p90": {"packs": 0, "dp": 0}}
    if progress["inventory_status"] != "complete":
        return result | {"status": "unavailable", "reason": "inventory", "samples": 0}
    common, rare = tuple(pack.get("common_pool", ())), tuple(pack.get("rare_pool", ()))
    if not common or not rare or set(common + rare) != set(pack["cards"]):
        return result | {"status": "unavailable", "reason": "pools", "samples": 0}
    counts = inventory["owned"]
    owned = tuple((card, counts.get(str(card), 0)) for card in sorted(set(pack["cards"])))
    results = completion_samples(common, rare, owned, goal, scenario)
    return result | {"status": "available", "completed_trials": len(results),
                     "p50": quantile(results, PROJECTION_SAMPLES, .5, PROJECTION_HORIZON, pack["price"]),
                     "p90": quantile(results, PROJECTION_SAMPLES, .9, PROJECTION_HORIZON, pack["price"])}


def register_pack_routes(app, monitor, catalog):
    packs = {pack["id"]: pack for pack in catalog.packs}
    art = PackArt(getattr(catalog, "game_dir", None), getattr(catalog, "archive", None))
    projection_locks = {pack_id: Lock() for pack_id in packs}

    def lookup(pack_id):
        if pack_id not in packs:
            raise HTTPException(404, "Pack unavailable")
        return packs[pack_id]

    def summary(pack, snapshot, inventory, goal, targets=()):
        return {key: pack[key] for key in ("id", "name", "series", "series_index", "price")} | {
            "progress": pack_progress(pack, inventory, goal, targets), "unlock": unlock_state(pack, snapshot),
            "art": art.describe(pack.get("code")),
        }

    def artwork_response(image):
        if not image or not image.startswith(PNG_SIGNATURE):
            raise HTTPException(404, "Artwork unavailable")
        return Response(image, media_type="image/png", headers=ART_HEADERS)

    @app.get("/api/pack-studio")
    def storefront(goal: Goal = "1", targets: str = Query("", max_length=1500)):
        required = target_requirements(targets, int(goal))
        snapshot = monitor.data() or {}
        inventory = project_inventory(snapshot, catalog)
        result = {"status": catalog.status, "items": [summary(pack, snapshot, inventory, int(goal), required)
                                                      for pack in packs.values()]}
        discovery = getattr(app.state, "catalog_discovery", None)
        if discovery is not None:
            result["catalog_discovery"] = discovery()
        return result

    @app.get("/api/pack-studio/showcase")
    def showcase(response: Response):
        response.headers["Cache-Control"] = "no-store"
        with monitor.lock:
            profile = monitor.store.profile
            snapshot = monitor.data() or {}
        hour = int(time()) // SHOWCASE_INTERVAL
        unlocked = [pack_id for pack_id, pack in packs.items() if unlock_state(pack, snapshot) == "unlocked"]
        featured = showcase_pack_ids(unlocked, profile, hour)
        inventory = project_inventory(snapshot, catalog) if featured else None
        items = [summary(packs[pack_id], snapshot, inventory, 1) for pack_id in featured]
        remaining = (hour + 1) * SHOWCASE_INTERVAL - time()
        return {"status": catalog.status, "items": items, "refresh_in_ms": max(0, ceil(remaining * 1000))}

    @app.get("/api/pack-studio/recommendation")
    def recommendation(response: Response, deficits: str = Query("", max_length=MAX_DECK_DEFICITS * 8 - 1),
                       budget: int | None = Query(None, ge=0, le=(1 << 63) - 1),
                       version: str | None = Query(None, pattern=r"^[0-9a-f]{64}$")):
        response.headers["Cache-Control"] = "no-store"
        try:
            required = deck_deficits(deficits)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        with monitor.lock:
            result = {"status": "unavailable", "profile": monitor.store.profile, "version": None,
                      "dp": None, "budget_dp": None, "recommendation": None}
            try:
                original, _, current = read_stable(monitor.save)
            except (OSError, ValueError):
                return result | {"code": "save_unavailable"}
            try:
                snapshot = parse_save(original)
            except ValueError:
                return result | {"code": "save_corrupt"}

        dp = snapshot["dp"]
        budget_dp = max(0, dp if budget is None else min(dp, budget))
        result.update(version=current, dp=dp, budget_dp=budget_dp)
        if version is not None and version != current:
            return result | {"code": "version_changed"}
        result["sources"] = acquisition_sources(packs.values(), snapshot, required)
        if not snapshot["unlocks"]["content_flags"] & SHOP_CONTENT_FLAG:
            return result | {"code": "shop_locked"}
        if not packs:
            return result | {"code": "catalog_unavailable"}
        if not required:
            return result | {"status": "no_match", "code": "no_deficits"}
        ranked = ranked_packs(packs.values(), snapshot, required, budget_dp)
        if not ranked:
            return result | {"status": "no_match", "code": "no_accessible_pack"}
        inventory = project_inventory(snapshot, catalog)
        return result | {"status": "available", "code": None, "recommendation": ranked[0], "ranked": ranked,
                         "estimate": estimate_acquisition(packs, ranked, inventory, snapshot["collection"]["owned"],
                                                          required, budget_dp)}

    @app.get("/api/pack-studio/card-odds")
    def card_odds(response: Response, card_id: int = Query(..., gt=0, lt=CARD_CAPACITY),
                  copies: int = Query(1, ge=1, le=3)):
        from booster_opening import MODEL

        response.headers["Cache-Control"] = "no-store"
        result = {"card_id": card_id, "copies": copies, "owned": None, "raw_owned": None, "dp": None,
                  "shop_open": None, "packs": [],
                  "status": "unavailable", "model": scenario_metadata(MODEL)}
        if not packs:
            return result | {"code": "catalog_unavailable"}
        if card_id not in catalog.cards:
            return result | {"code": "card_missing"}
        with monitor.lock:
            result["profile"] = monitor.store.profile
            try:
                original, _, version = read_stable(monitor.save)
            except (OSError, ValueError):
                return result | {"code": "save_unavailable"}
            try:
                snapshot = parse_save(original)
            except ValueError:
                return result | {"code": "save_corrupt"}
        inventory = project_inventory(snapshot, catalog)
        result.update(version=version, dp=snapshot["dp"], raw_owned=snapshot["collection"]["owned"].get(str(card_id), 0),
                      shop_open=bool(snapshot["unlocks"]["content_flags"] & SHOP_CONTENT_FLAG))
        result["packs"] = [acquisition_pack_odds(pack, snapshot, inventory, card_id, copies, MODEL)
                           for pack in packs.values() if card_id in pack["cards"]]
        if inventory["inventory_status"] != "complete":
            return result | {"code": "inventory"}
        return result | {"status": "available", "code": None, "owned": inventory["owned"].get(str(card_id), 0)}

    @app.get("/api/packs/{pack_id}")
    def pack_detail(pack_id: int, goal: Goal = "1", targets: str = Query("", max_length=1500)):
        pack = lookup(pack_id)
        snapshot = monitor.data() or {}
        inventory = project_inventory(snapshot, catalog)
        return summary(pack, snapshot, inventory, int(goal), target_requirements(targets, int(goal)))

    @app.get("/api/packs/{pack_id}/projection")
    def estimate(pack_id: int, goal: Goal = "1", scenario: Scenario = "uniform"):
        pack = lookup(pack_id)
        inventory = project_inventory(monitor.data() or {}, catalog)
        with projection_locks[pack_id]:
            return pack_projection(pack, inventory, int(goal), scenario)

    @app.get("/api/packs/{pack_id}/art")
    def pack_art(pack_id: int, portrait: int = Query(0, ge=0, le=1)):
        pack = lookup(pack_id)
        try:
            image = art.image(pack.get("code"), portrait)
        except ARCHIVE_ERRORS:
            image = None
        return artwork_response(image)

    @app.get("/api/pack-studio/wrappers")
    def wrapper_atlas():
        try:
            image = art.archive.read(ATLAS_NAME) if art.archive else None
        except ARCHIVE_ERRORS:
            image = None
        return artwork_response(image)
