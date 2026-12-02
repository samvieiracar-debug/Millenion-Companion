"""Project a save's collection with the installed game's starter cards."""

from collections.abc import Mapping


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
