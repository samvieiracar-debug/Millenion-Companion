"""Read achievements from Steam's local stats schema and per-account cache."""

from datetime import datetime, timezone
from pathlib import Path

from save_reader import APP_ID, steam_roots

SIZE_LIMIT = 2_000_000
FIXED_TYPES = {2: 4, 3: 4, 4: 4, 6: 4, 7: 8, 10: 8}

# Link Evolution does not supply Brazilian Portuguese for every Steam cache.
# Keep the official IDs and unlock criteria alongside the UI translations.
ACHIEVEMENT_LABELS = {
    "ID_TIME_TO_DUEL": ("É Hora do Duelo", "Conclua a campanha de Yu-Gi-Oh!.", "campaign"),
    "ID_GET_YOUR_GAME_ON": ("Hora de Jogar", "Conclua a campanha de Yu-Gi-Oh! GX.", "campaign"),
    "ID_LETS_REV_IT_UP": ("Pé no Acelerador", "Conclua a campanha de Yu-Gi-Oh! 5D’s.", "campaign"),
    "ID_FEEL_THE_FLOW": ("Sinta o Fluxo", "Conclua a campanha de Yu-Gi-Oh! ZEXAL.", "campaign"),
    "ID_RELEASE": ("Tributo", "Realize uma Invocação-Tributo.", "summon"),
    "ID_POLYMERIZATION": ("Polimerização", "Realize uma Invocação-Fusão.", "summon"),
    "ID_OVERLAY_NETWORK": ("Rede de Sobreposição", "Realize uma Invocação-Xyz.", "summon"),
    "ID_TUNING": ("Sintonia", "Realize uma Invocação-Sincro.", "summon"),
    "ID_PENDULUM_SWING": ("Balanço do Pêndulo", "Realize uma Invocação-Pêndulo.", "summon"),
    "ID_YUJO_DUEL": ("Duelo Yu-Jo", "Vença uma partida multijogador não ranqueada.", "duel"),
    "ID_PRO_DUEL": ("Duelo Profissional", "Vença uma partida multijogador ranqueada.", "duel"),
    "ID_LOCKDOWN_DUEL": ("Duelo em Confinamento", "Vença uma partida de Pacote de Batalha.", "duel"),
    "ID_DUELIST_ALLIANCE": ("Aliança de Duelistas", "Desbloqueie todos os avatares.", "collection"),
    "ID_DUEL_MASTER": ("Mestre dos Duelos", "Vença todos os Desafios de Duelista.", "duel"),
    "ID_ALLOUT_ATTACK": ("Ataque Total", "Cause 200.000 de dano com monstros atacantes.", "duel"),
    "ID_FINAL_FLAME": ("Chama Final", "Cause 100.000 de dano de efeito.", "duel"),
    "ID_STAUNCH_DEFENDER": ("Defensor Firme", "Cause 50.000 de dano com monstros defensores.", "duel"),
    "ID_CHAIN_STRIKE": ("Ataque em Corrente", "Forme 100 correntes.", "duel"),
    "ID_LIBRARIAN": ("Bibliotecário", "Crie seu primeiro baralho.", "collection"),
    "ID_HISTORIAN": ("Historiador", "Crie cinco baralhos.", "collection"),
    "ID_OBLITERATE": ("Oblitere!", "Vença um duelo com todas as cartas de Exodia na mão.", "duel"),
    "ID_SWING_INTO_ACTION": ("Entre em Ação", "Conclua a campanha de Yu-Gi-Oh! ARC-V.", "campaign"),
    "ID_INTO_THE_VRAINS": ("Entre no VRAINS", "Conclua a campanha de Yu-Gi-Oh! VRAINS.", "campaign"),
    "ID_DATA_STORM": ("Tempestade de Dados", "Realize uma Invocação-Link.", "summon"),
}


def read_binary_keyvalues(path):
    with path.open("rb") as stream:
        data = stream.read(SIZE_LIMIT + 1)
    if len(data) > SIZE_LIMIT:
        raise ValueError("Steam stats cache exceeds size limit")

    def read_string(offset):
        end = data.index(0, offset)
        return data[offset:end].decode("utf-8"), end + 1

    def read_object(offset, depth):
        if depth >= 32:
            raise ValueError("Invalid Steam stats nesting")
        result = {}
        while offset < len(data):
            kind = data[offset]
            offset += 1
            if kind in (8, 11):
                return result, offset
            key, offset = read_string(offset)
            if kind == 0:
                value, offset = read_object(offset, depth + 1)
            elif kind == 1:
                value, offset = read_string(offset)
            elif kind in FIXED_TYPES:
                end = offset + FIXED_TYPES[kind]
                if end > len(data):
                    raise ValueError("Truncated Steam stats cache")
                value = int.from_bytes(data[offset:end], "little")
                offset = end
            else:
                raise ValueError(f"Unsupported Steam stats data type {kind}")
            result[key] = value
        raise ValueError("Missing Steam stats terminator")

    value, _ = read_object(0, 0)
    return value


def save_account_id(save):
    parents = save.parents
    if (
        len(parents) < 5 or parents[0].name != "remote"
        or parents[1].name != APP_ID or parents[3].name != "userdata"
    ):
        return None
    account = parents[2].name
    if account.isascii() and account.isdecimal() and len(account) <= 10:
        return int(account)
    return None


def localized(value, language, fallback="", translated=""):
    if language in {"brazilian", "portuguese"}:
        if isinstance(value, dict):
            original = value.get("brazilian") or value.get("portuguese")
            if original:
                return original
        if translated:
            return translated
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return value.get(language) or value.get("english") or fallback
    return fallback


def cache_record(schema, progress, language):
    items = []
    groups = schema[APP_ID]["stats"]
    for group, settings in groups.items():
        user_group = progress.get(group, {})
        bits = user_group.get("data", 0)
        for index, definition in settings.get("bits", {}).items():
            display = definition.get("display", {})
            key = definition["name"]
            title_pt, desc_pt, category = ACHIEVEMENT_LABELS.get(key, ("", "", "duel"))
            unlocked = bool(bits & (1 << int(index)))
            stamp = user_group.get("AchievementTimes", {}).get(index)
            items.append({
                "id": key,
                "name": localized(display.get("name"), language, key, title_pt),
                "description": localized(display.get("desc"), language, translated=desc_pt),
                "category": category,
                "unlocked": unlocked,
                "unlocked_at": datetime.fromtimestamp(stamp, timezone.utc).isoformat()
                if unlocked and stamp else None,
            })
    return items


def read_achievements(save, language="pt"):
    source = "steam-cache"
    save = Path(save)
    account = save_account_id(save)
    if account is None:
        return {"status": "missing_account", "items": [], "source": source}
    locale = "brazilian" if language == "pt" else "english"
    for root in dict.fromkeys([save.parents[4], *steam_roots()]):
        directory = root / "appcache" / "stats"
        schema_path = directory / f"UserGameStatsSchema_{APP_ID}.bin"
        user_path = directory / f"UserGameStats_{account}_{APP_ID}.bin"
        if not schema_path.is_file() or not user_path.is_file():
            continue
        try:
            schema = read_binary_keyvalues(schema_path)
            progress = read_binary_keyvalues(user_path)["cache"]
            items = cache_record(schema, progress, locale)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError):
            return {"status": "unavailable", "items": [], "source": source}
        return {"status": "available", "items": items, "source": source}
    return {"status": "missing_cache", "items": [], "source": source}
