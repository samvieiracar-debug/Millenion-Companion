"""Shared filtering for the installed game's catalog."""

from collections import defaultdict
from typing import Annotated, Literal
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator

from save_reader import CARD_CAPACITY


class SearchScope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pack: StrictInt | None = Field(None, ge=0)
    goal: StrictInt = 1
    restriction: Literal["restricted", "forbidden", "limited", "semi-limited"] | None = None

    @field_validator("goal")
    @classmethod
    def valid_goal(cls, value):
        if value not in (1, 3):
            raise ValueError("Escolha a meta de uma ou três cópias.")
        return value


class FacetChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    values: list[str] = Field(max_length=100)
    mode: Literal["any", "all", "exclude"] = "any"


class FacetRange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    min: StrictInt | None = None
    max: StrictInt | None = None
    state: Literal["known", "variable", "na"] | None = None


class CatalogQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str = Field("", max_length=120)
    mode: Literal["name", "effect", "passcode"] = "name"
    language: str | None = Field(None, max_length=12)
    sort: Literal["name_asc", "name_desc", "stars_asc", "stars_desc", "type", "series", "pack",
                  "attack_desc", "defense_desc"] = "name_asc"
    scope: SearchScope = Field(default_factory=SearchScope)
    facets: dict[str, list[str] | FacetChoice | FacetRange | StrictBool] = Field(default_factory=dict, max_length=24)
    exclude_ids: list[Annotated[StrictInt, Field(ge=1, lt=CARD_CAPACITY)]] = Field(default_factory=list, max_length=90)
    page: StrictInt = Field(1, ge=1, le=100_000)
    limit: StrictInt = Field(40, ge=1, le=100)


CHOICE_FIELDS = {
    "type": ("type", False), "monster_effect": ("monster_effect", False), "subtype": ("subtypes", True),
    "attribute": ("attribute", False), "race": ("race", False),
    "archetype": ("archetypes", True), "section": ("section", False),
    "restriction": ("restriction", False), "function": ("functions", True),
    "arrows": ("arrows", True),
}
NUMERIC_LIMITS = {
    "level": (0, 15), "rank": (0, 15), "link": (1, 8), "scale": (0, 15),
    "attack": (0, 5000), "defense": (0, 5000), "quantity": (0, 3),
}
RARITY_CHOICES = ("common", "rare", "mixed")
RESTRICTED = frozenset(("forbidden", "limited", "semi-limited"))
MONSTER_MECHANICS = ("ritual", "fusion", "synchro", "xyz", "link", "pendulum")
TYPE_ORDER = {group: order for order, group in enumerate(
    ("monster", "normal_monster", "effect_monster", *MONSTER_MECHANICS, "other_monster", "spell", "trap")
)}
SUMMARY_KEYS = (
    "id", "name", "type", "subtype", "subtypes", "attribute", "race", "extra", "image", "passcode",
    "level", "rank", "link", "scale", "arrows", "attack", "attack_state", "defense", "defense_state",
    "restriction", "functions", "packs", "archetypes",
)


def search_key(value):
    return " ".join("".join(
        letter for letter in unicodedata.normalize("NFKD", value.casefold())
        if not unicodedata.combining(letter)
    ).split())


def choice_values(card, key, field):
    if key == "section":
        return frozenset(("extra" if card.get("extra") else "main",))
    values = card.get(field)
    if key == "subtype" and values is None:
        values = card.get("subtype")
    if key == "attribute" and card.get("type") != "monster":
        return frozenset()
    if isinstance(values, str):
        return frozenset((values,)) if values else frozenset()
    return frozenset(values or ())


def card_type_group(card_type, subtypes):
    if card_type != "monster":
        return card_type if card_type in ("spell", "trap") else None
    for mechanic in MONSTER_MECHANICS:
        if mechanic in subtypes:
            return mechanic
    if "normal" in subtypes:
        return "normal_monster"
    if "effect" in subtypes:
        return "effect_monster"
    return "other_monster"


def match_choices(selected, mode, available):
    if mode == "all":
        return selected <= available
    found = not selected.isdisjoint(available)
    return not found if mode == "exclude" else found


def match_range(bounds, value, state):
    if bounds.state is not None and state != bounds.state:
        return False
    if bounds.min is None and bounds.max is None:
        return True
    return (value is not None and (bounds.min is None or bounds.min <= value)
            and (bounds.max is None or value <= bounds.max))


def match_ranges(ranges, card, copies):
    for key, bounds in ranges.items():
        value = copies if key == "quantity" else card.get(key)
        state = card.get(f"{key}_state", "known" if value is not None else "na")
        if not match_range(bounds, value, state):
            return False
    return True


def numeric_sort(card, field, direction):
    if field == "stars":
        # Xyz has a Rank, while Link and non-monster cards have no stars.
        value = card.get("level")
        if value is None:
            value = card.get("rank")
    else:
        value = card.get(field)
    return value is None, (value or 0) * direction


class CatalogSearch:
    def __init__(self, catalog):
        self.cards = sorted(catalog.cards.values(), key=lambda card: (search_key(card["name"]), card["id"]))
        self.language = catalog.language
        self.packs = {pack["id"]: pack for pack in catalog.packs}
        self.pack_order = {
            pack_id: (search_key(pack["name"]), pack_id, pack["name"]) for pack_id, pack in self.packs.items()
        }
        self.series_order = {
            pack_id: (pack["series_index"], pack["series"]) for pack_id, pack in self.packs.items()
            if isinstance(pack.get("series_index"), int) and pack.get("series")
        }
        self.pack_cards = defaultdict(list)
        self.text = {}
        self.choices = {}
        self.type_groups = {}
        self.rarities = defaultdict(dict)
        values = defaultdict(set)
        for pack_id, pack in self.packs.items():
            members = set(pack["cards"])
            rare = set(pack.get("rare_pool", pack.get("rare", ()))) & members
            common = (set(pack["common_pool"]) & members if "common_pool" in pack else members - rare)
            for card_id in common | rare:
                self.rarities[card_id][pack_id] = frozenset(
                    label for group, label in ((rare, "rare"), (common, "common")) if card_id in group
                )
        for card in self.cards:
            card_id = card["id"]
            for pack_id in card.get("packs", ()):
                self.pack_cards[pack_id].append(card)
            name = search_key(card["name"])
            code = f"{card['passcode']:08d}" if card.get("passcode") else ""
            self.text[card_id] = {
                "name": name, "effect": search_key(card.get("description", "")), "passcode": code,
                "legacy": search_key(f"{card['name']} {card_id} {card.get('passcode') or ''}"),
            }
            fields = {key: choice_values(card, key, field) for key, (field, _) in CHOICE_FIELDS.items()}
            subtypes = fields["subtype"]
            card_type = card.get("type")
            group = self.type_groups[card_id] = card_type_group(card_type, subtypes)
            if group is not None:
                fields["type"] |= {group}
            fields["monster_effect"] = (frozenset(("with_effect" if "effect" in subtypes else "without_effect",))
                                        if card_type == "monster" and subtypes else frozenset())
            self.choices[card_id] = fields
            for key, choices in fields.items():
                values[key].update(choices)
        self.facets = {
            key: {"values": sorted(values[key], key=search_key), "multi": multi}
            for key, (_, multi) in CHOICE_FIELDS.items() if values[key]
        }
        if "type" in self.facets:
            self.facets["type"]["values"].sort(key=lambda group: TYPE_ORDER.get(group, len(TYPE_ORDER)))
        if self.packs:
            self.facets["pack"] = {
                "values": [str(pack_id) for pack_id in sorted(self.packs)],
                "labels": {str(pack_id): pack["name"] for pack_id, pack in self.packs.items()},
                "multi": False,
            }
            self.facets["rarity"] = {"values": list(RARITY_CHOICES), "multi": False}
        self.facets["ownership"] = {"values": ["owned", "missing"], "multi": False}
        self.facets["recently_acquired"] = {"boolean": True}
        for key, (low, high) in NUMERIC_LIMITS.items():
            if key == "quantity":
                states = []
            else:
                states = sorted({card.get(f"{key}_state", "known" if card.get(key) is not None else "na")
                                 for card in self.cards})
                if set(states) <= {"na"}:
                    continue
            self.facets[key] = {"min": low, "max": high, "states": states}

    def metadata(self):
        return {"available": bool(self.cards), "language": self.language,
                "languages": [self.language] if self.language else [], "facets": self.facets}

    def compile_facets(self, facets):
        ranges = {}
        choices = {}
        recent = facets.get("recently_acquired")
        for key, raw in facets.items():
            if key not in self.facets:
                raise ValueError(f"Filtro indisponível: {key}.")
            if key == "recently_acquired":
                if not isinstance(raw, bool):
                    raise ValueError("Use um valor lógico para aquisições recentes.")
            elif key in NUMERIC_LIMITS:
                if not isinstance(raw, FacetRange):
                    raise ValueError(f"Use uma faixa numérica em {key}.")
                lo, hi = NUMERIC_LIMITS[key]
                begin = lo if raw.min is None else raw.min
                end = hi if raw.max is None else raw.max
                states = self.facets[key]["states"]
                if not lo <= begin <= end <= hi or (raw.state is not None and raw.state not in states):
                    raise ValueError(f"Faixa inválida para {key}.")
                if raw.state in ("na", "variable") and (raw.min is not None or raw.max is not None):
                    raise ValueError(f"Selecione o estado ou a faixa numérica em {key}.")
                if raw.state is not None or raw.min is not None or raw.max is not None:
                    ranges[key] = raw
            else:
                option = self.facets[key]
                if isinstance(raw, FacetChoice):
                    selected, mode = raw.values, raw.mode
                elif isinstance(raw, list):
                    selected, mode = raw, "any"
                else:
                    raise ValueError(f"Use uma lista de valores em {key}.")
                if key == "ownership" and selected == ["all"]:
                    continue
                if len(selected) > 100 or not set(selected).issubset(option["values"]):
                    raise ValueError(f"Valor inválido para {key}.")
                if selected:
                    if not option["multi"] and mode == "all" and len(set(selected)) > 1:
                        raise ValueError(f"Use qualquer ou excluir em {key}.")
                    choices[key] = (frozenset(selected), mode)
        return ranges, choices, recent

    def card_rarities(self, card_id, scope_pack=None, included_packs=None):
        available = self.rarities[card_id] if card_id in self.rarities else {}
        if scope_pack is not None:
            values = available.get(scope_pack, frozenset())
        else:
            values = frozenset(label for pack_id, labels in available.items()
                               if included_packs is None or str(pack_id) in included_packs for label in labels)
        return values | {"mixed"} if len(values) == 2 else values

    def summary(self, card, owned, recent, rarities=None, *, first_copies=None):
        card_id = card["id"]
        result = {key: card.get(key) for key in SUMMARY_KEYS}
        result["owned"] = owned.get(str(card_id), 0)
        result["recent"] = card_id in recent
        result["new_until"] = (first_copies or {}).get(card_id)
        if rarities is None:
            rarities = self.card_rarities(card_id)
        result["rarity"] = next((label for label in ("mixed", "rare", "common") if label in rarities), None)
        return result

    def group_for_sort(self, card, order, allowed_packs):
        if order == "type":
            group = self.type_groups[card["id"]]
            return TYPE_ORDER.get(group, len(TYPE_ORDER)), group
        ranking = self.series_order if order == "series" else self.pack_order
        # A card can have several sources, but appears once under its first matching group.
        key = min((ranking[pack] for pack in card.get("packs", ()) if pack in ranking
                   and (allowed_packs is None or pack in allowed_packs)), default=None)
        return (key is None, key), key[-1] if key is not None else None

    def find(self, query, inventory, recent, *, first_copies=None, legacy_type=None, legacy_ownership="all"):
        legacy = legacy_type is not None
        ranges, choices, recent_filter = self.compile_facets(query.facets)
        q = search_key(query.q)
        text_mode = "legacy" if legacy else query.mode
        owned = inventory["owned"]
        connected = inventory["inventory_status"] != "unavailable"
        scope_pack = query.scope.pack
        goal = query.scope.goal
        restriction = query.scope.restriction
        restricted_to = RESTRICTED if restriction == "restricted" else {restriction} if restriction else None
        pack_choice = choices.get("pack")
        rarity_packs = pack_choice[0] if pack_choice and pack_choice[1] != "exclude" else None
        matched = []
        excluded = set(query.exclude_ids)
        search_cards = self.cards if scope_pack is None else self.pack_cards.get(scope_pack, ())
        for card in search_cards:
            card_id = card["id"]
            if card_id in excluded or (restricted_to is not None and card.get("restriction") not in restricted_to):
                continue
            copies = owned.get(str(card_id), 0)
            if q and q not in self.text[card_id][text_mode]:
                continue
            if legacy and (legacy_type not in ("", "all", card.get("type"))
                           or (legacy_ownership != "all" and (legacy_ownership == "owned") != bool(copies))):
                continue
            if recent_filter is not None and recent_filter != (card_id in recent):
                continue
            if not connected and ("quantity" in ranges or "ownership" in choices):
                continue
            if not match_ranges(ranges, card, copies):
                continue
            if choices:
                fields = self.choices[card_id] | {
                    "pack": frozenset(map(str, card.get("packs", ()))),
                    "rarity": self.card_rarities(card_id, scope_pack, rarity_packs),
                    "ownership": frozenset(("owned" if copies >= goal else "missing",)),
                }
                if any(not match_choices(selected, mode, fields[key]) for key, (selected, mode) in choices.items()):
                    continue
            matched.append(card)

        order = query.sort
        groups = None
        if order in ("type", "series", "pack"):
            allowed_packs = None
            if scope_pack is not None:
                allowed_packs = {scope_pack}
            elif rarity_packs is not None:
                allowed_packs = {int(pack) for pack in rarity_packs}
            groups = {card["id"]: self.group_for_sort(card, order, allowed_packs) for card in matched}
            matched.sort(key=lambda card: groups[card["id"]][0])
        elif order == "name_desc":
            matched.sort(key=lambda card: self.text[card["id"]]["name"], reverse=True)
        elif order != "name_asc":
            field, trend = order.split("_")
            direction = -1 if trend == "desc" else 1
            matched.sort(key=lambda card: numeric_sort(card, field, direction))

        total = len(matched)
        start = (query.page - 1) * query.limit
        items = []
        for card in matched[start:start + query.limit]:
            item = self.summary(card, owned, recent, self.card_rarities(card["id"], scope_pack, rarity_packs),
                                first_copies=first_copies)
            if groups is not None:
                item["sort_group"] = groups[card["id"]][1]
            items.append(item)
        return {
            "items": items,
            "total": total, "page": query.page, "limit": query.limit,
            "pages": max(1, (total + query.limit - 1) // query.limit),
            "available": bool(self.cards), "language": self.language,
            "inventory_status": inventory["inventory_status"],
            "restrictions_available": "restriction" in self.facets,
        }
