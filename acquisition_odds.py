"""Conditional drop probabilities for planning an individual card acquisition."""


ODDS_MODEL = "link-evolution-steam-weights-v1"
ODDS_SOURCE = "https://steamcommunity.com/app/1150640/discussions/0/1871749460500586614/"
ODDS_BUILD = "66111c28a79a557f9bf0ac4cda78bb37f8bedcc44596cc6dca68c432bf6b21a1"
RAND_CARDINALITY = 32768
BASE_WEIGHT = 10
CAPPED_WEIGHT = 1
COPY_CAP = 3


def scenario_metadata(model):
    return {
        "id": ODDS_MODEL,
        "source_url": ODDS_SOURCE,
        "basis": "verified_steam_weights_independent_draws",
        "build_sha256": ODDS_BUILD,
        "base_weight": BASE_WEIGHT,
        "repeat_weight": CAPPED_WEIGHT,
        "repeat_from_owned": COPY_CAP,
        "scenarios": (CAPPED_WEIGHT / BASE_WEIGHT,),
        "common_slots": model["common_draws"],
        "rare_slots": model["rare_draws"],
        "official_repeat_weight": CAPPED_WEIGHT,
        "owned_basis": "raw_save",
        "rand_cardinality": RAND_CARDINALITY,
        "includes_modulo_bias": True,
        "independent_draws": True,
        "predicts_native_rng": False,
    }


def weighted_slot_probability(pool, card_id, is_capped):
    weights = [CAPPED_WEIGHT if item != card_id and is_capped(item) else BASE_WEIGHT for item in pool]
    denominator = sum(weights)
    quotient, remainder = divmod(RAND_CARDINALITY, denominator)
    start = hits = 0
    for item, weight in zip(pool, weights):
        if item == card_id:
            hits += quotient * weight + max(0, min(weight, remainder - start))
        start += weight
    return hits / RAND_CARDINALITY


def pool_scenario(pool, slots, card_id, owned):
    # Native expansion retains every listed entry in its original order.
    cap = lambda item: owned.get(str(item), 0) >= COPY_CAP
    target = pool.count(card_id)
    capped = sum(item != card_id and cap(item) for item in pool)
    entries = len(pool)
    return {
        "slots": slots,
        "entries": entries,
        "target_entries": target,
        "capped_entries": capped,
        "probability": weighted_slot_probability(pool, card_id, cap),
        "upper_probability": weighted_slot_probability(pool, card_id, lambda _: True),
    }


def combine(left, right):
    """Convolve copy counts, absorbing all outcomes at the required total."""
    goal = len(left) - 1
    result = [0.0] * (goal + 1)
    for first, p_left in enumerate(left):
        for second, p_right in enumerate(right):
            result[min(goal, first + second)] += p_left * p_right
    return result


def repeat_draw(probability, draws, copies):
    result = [1.0] + [0.0] * copies
    power = [1 - probability, probability] + [0.0] * (copies - 1)
    while draws:
        if draws % 2:
            result = combine(result, power)
        power = combine(power, power)
        draws //= 2
    return result


def quantity_odds(common, rare, quantity, copies):
    """Calculate scenario tails without subtracting nearly equal probabilities."""
    def count_distributions(key, packs):
        return combine(repeat_draw(common[key], packs * common["slots"], copies),
                       repeat_draw(rare[key], packs * rare["slots"], copies))

    def reach(chances):
        return min(1.0, sum(chances[1:])), min(1.0, chances[-1])

    at_least_one, complete = reach(count_distributions("probability", quantity))
    upper_at_least_one, upper_complete = reach(
        combine(count_distributions("probability", min(quantity, 1)),
                count_distributions("upper_probability", max(0, quantity - 1))))
    return {
        "at_least_one": at_least_one,
        "complete": complete,
        "upper_at_least_one": max(at_least_one, upper_at_least_one),
        "upper_complete": max(complete, upper_complete),
    }
