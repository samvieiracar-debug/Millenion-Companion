"""Project a save's collection with the installed game's starter cards."""

from collections.abc import Mapping
from time import time


RECENT_CARD_SECONDS = 24 * 60 * 60


def recent_card_activity(store, catalog, at=None):
    stamp = time() if at is None else at
    starter = getattr(catalog, "starter_owned", {})
    recent = set()
    new = {}
    for row in store.recent_card_gains(stamp - RECENT_CARD_SECONDS):
        card_id = row["card_id"]
        if not card_id:
            continue
        recent.add(card_id)
        first_copy = row["first_copy_at"]
        if first_copy is not None and not starter.get(card_id, 0) and first_copy + RECENT_CARD_SECONDS > stamp:
            new[card_id] = first_copy + RECENT_CARD_SECONDS
    return recent, new


def project_inventory(snapshot, catalog):
    collection = (snapshot or {}).get("collection", {})
    raw = collection.get("owned")
    starter = getattr(catalog, "starter_owned", {})
    total_catalog = len(getattr(catalog, "cards", {})) or collection.get("total_catalog")
    owned = {}
    status = "unavailable"
    if isinstance(raw, Mapping):
        owned = {str(card_id): min(3, count) for card_id, count in raw.items() if count > 0}
        for card_id, count in starter.items():
            key = str(card_id)
            if count > 0:
                owned[key] = min(3, owned.get(key, 0) + count)
        status = "complete" if getattr(catalog, "starter_status", None) == "complete" else "partial"
    return {
        "owned": owned,
        "distinct": len(owned),
        "copies": sum(owned.values()),
        "total_catalog": total_catalog,
        "inventory_status": status,
    }
