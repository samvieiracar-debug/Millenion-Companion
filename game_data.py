"""Read the card catalog from a local installation of Link Evolution (2020)."""

from collections import Counter
from functools import cached_property
from pathlib import Path
import re
import struct
from card_images import image_id

from duelist_gallery import build_gallery
from save_reader import APP_ID, SERIES, steam_roots

ARCHIVE_NAME = "YGO_2020"
ARCHIVE_ERRORS = (OSError, KeyError, ValueError, struct.error)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
INSTALL_DIRECTORY = "Yu-Gi-Oh! Legacy of the Duelist Link Evolution"
ATTRIBUTES = ("", "light", "dark", "water", "fire", "earth", "wind", "divine", "spell", "trap")
RACES = (
    "", "Dragon", "Zombie", "Fiend", "Pyro", "Sea Serpent", "Rock", "Machine",
    "Fish", "Dinosaur", "Insect", "Beast", "Beast-Warrior", "Plant", "Aqua",
    "Warrior", "Winged Beast", "Fairy", "Spellcaster", "Thunder", "Reptile",
    "Psychic", "Wyrm", "Cyberse", "Divine-Beast",
)
MONSTER_KINDS = {
    0: ("normal",), 1: ("effect",), 2: ("fusion",), 3: ("fusion", "effect"),
    4: ("ritual",), 5: ("ritual", "effect"), 6: ("toon", "effect"),
    7: ("spirit", "effect"), 8: ("union", "effect"), 9: ("gemini", "effect"),
    15: ("tuner", "normal"), 16: ("tuner", "effect"), 17: ("synchro",),
    18: ("synchro", "effect"), 19: ("synchro", "tuner", "effect"),
    20: ("tuner", "effect"), 21: ("synchro", "effect"), 22: ("xyz",), 23: ("xyz", "effect"),
    24: ("flip", "effect"), 25: ("pendulum", "normal"), 26: ("pendulum", "effect"),
    27: ("effect", "special-summon"), 28: ("toon", "effect", "special-summon"),
    29: ("spirit", "effect", "special-summon"), 30: ("tuner", "effect", "special-summon"),
    31: ("tuner", "effect", "special-summon"), 32: ("tuner", "flip", "effect"),
    33: ("pendulum", "tuner", "effect"), 34: ("xyz", "pendulum", "effect"),
    35: ("pendulum", "flip", "effect"), 36: ("synchro", "pendulum", "effect"),
    37: ("tuner", "union", "effect"), 38: ("ritual", "spirit", "effect"),
    39: ("fusion", "tuner"), 40: ("pendulum", "effect", "special-summon"),
    41: ("fusion", "pendulum", "effect"), 42: ("link",), 43: ("link", "effect"),
    44: ("pendulum", "tuner", "normal"), 45: ("pendulum", "spirit", "effect"),
}
SPELL_SUBTYPES = ("normal", "counter", "field", "equip", "continuous", "quick-play", "ritual")
LINK_ARROWS = ("top-left", "top", "top-right", "left", "right",
               "bottom-left", "bottom", "bottom-right")
EXTRA_KINDS = {"fusion", "synchro", "xyz", "link"}
STARTER_DECK_IDS = range(380, 385)
STARTER_YDC_HEADER = 0x648C
# Observed among the 529 .ydc files referenced by the Steam build's deck table.
CATALOG_YDC_HEADERS = frozenset({
    0x5EF0, 0x610A, STARTER_YDC_HEADER, 0x6A76, 0x6E95, 0x7151,
    0x84AB, 0x8A81, 0x90E2, 0x9AEB, 0x9BD7, 0xA10F,
})
CARD_FUNCTIONS = {
    "recover-lp": 1 << 0,
    "effect-damage": 1 << 1,
    "draw": 1 << 2,
    "negate": 1 << 4,
    "search": 1 << 5,
    "recover-from-graveyard": 1 << 6,
    "destroy": (1 << 10) | (1 << 11),
    "banish": 1 << 14,
}
GROUP_LABELS = {
    1: "Toon", 6: "Amazoness", 7: "Ninja", 9: "Elemental HERO", 10: "Destiny HERO",
    13: "Neos", 14: "Ojama", 15: "Batteryman", 16: "Dark World", 17: "B.E.S.",
    20: "Machina", 21: "Harpie", 22: "Roid", 24: "Neo-Spacian", 26: "Alien",
    28: "HERO", 30: "Gadget", 31: "Six Samurai", 32: "Crystal Beast",
    33: "Volcanic", 35: "Venom", 36: "Cloudian", 37: "Gladiator Beast",
    42: "Arcana Force", 43: "Fossil", 48: "Ice Barrier", 49: "Ally of Justice",
    50: "X-Saber", 51: "Worm", 52: "Lightsworn", 53: "Frog", 55: "Genex",
    56: "Mist Valley", 57: "Flamvell", 59: "Morphtronic", 61: "Naturia",
    63: "Red-Eyes", 64: "Blackwing", 65: "/Assault Mode", 67: "Jurrac",
    68: "R-Genex", 69: "Earthbound Immortal", 70: "Koa'ki Meiru",
    71: "Infernity", 72: "X-Saber", 73: "Fortune Lady", 74: "Dragunity",
    75: "Fortune Fairy", 76: "Synchron", 77: "Majestic", 78: "Reptilianne",
    79: "Shien", 80: "Junk", 81: "Watt", 82: "Malefic", 84: "Gem-Knight",
    85: "Laval", 86: "Vylon", 87: "Scrap", 89: "Fusion", 90: "Infernity",
    91: "Wisel", 92: "T.G.", 93: "Karakuri", 94: "Gishki", 95: "Gusto",
    96: "Evilswarm", 97: "Reactor", 98: "The Agent", 99: "Nordic",
    100: "Nordic Beast", 101: "Nordic Alfar", 102: "Nordic Ascendant",
    103: "Nordic Relic", 104: "Aesir", 105: "Symphonic Warrior", 106: "Resonator",
    107: "Masked HERO", 108: "Vision HERO", 109: "Meklord Emperor", 110: "Meklord Army",
    111: "Meklord", 112: "Wind-Up", 113: "Penguin", 114: "Evoltile", 115: "Evolsaur",
    116: "Trap Hole", 117: "Timelord", 118: "Constellar", 119: "Steelswarm",
    120: "Number", 121: "Gagaga", 122: "Gogogo", 123: "Photon",
    124: "Ninjitsu Art", 125: "Inzektor", 127: "Bounzer", 129: "Hieratic Seal",
    131: "Heroic", 132: "Chronomaly", 133: "Spellbook", 134: "Madolche",
    135: "Geargia", 136: "Xyz", 138: "Mermail", 139: "Abyss", 141: "Nimble",
    142: "Duston", 143: "Heraldic", 144: "Noble Knight", 145: "Fire King",
    146: "Galaxy", 147: "Noble Arms", 148: "Fire Fist", 149: "Fire Formation",
    150: "Hazy Flame", 151: "Hazy", 152: "ZW", 153: "Utopia",
    154: "Gimmick Puppet", 155: "Dododo", 156: "Battlin' Boxer",
    157: "Mecha Phantom Beast", 158: "Fire King Avatar", 159: "Number C",
    160: "CXyz", 162: "Super Defense Robot", 164: "Umbral Horror",
    165: "Star Seraph", 166: "Bujin", 167: "Traptrix", 168: "Hole",
    170: "Heroic Challenger", 171: "Malicevorous", 172: "Ghostrick", 173: "Vampire",
    175: "Cyber Dragon", 176: "Cybernetic", 177: "Sylvan", 178: "Necrovalley",
    179: "Zubaba", 180: "Fishborg", 181: "Rank-Up-Magic", 183: "Artifact",
    184: "Evolzar", 185: "Galaxy-Eyes", 186: "Tachyon", 189: "Odd-Eyes",
    190: "Legendary Dragon", 191: "Legendary Knight", 192: "Winged Kuriboh",
    193: "Stardust", 197: "Superheavy Samurai", 198: "Melodious",
    199: "Tellarknight", 200: "Shaddoll", 201: "Yang Zing", 202: "Performapal",
    203: "Change", 204: "Burning Abyss", 205: "U.A.", 206: "D/D", 207: "D/D/D",
    208: "Fluffal", 209: "Frightfur", 210: "Qliphort", 211: "Deskbot",
    212: "Goblin", 213: "Entity", 214: "Dark Contract", 215: "Gottoms",
    216: "Yosenju", 217: "Nekroz", 218: "Ritual Beast", 219: "Ritual Beast Tamer",
    220: "Spiritual Beast", 221: "Raidraptor", 222: "Infernoid", 223: "Jinzo",
    224: "Gaia", 225: "Monarch", 226: "Charmer", 227: "Familiar-Possessed",
    230: "Power Tool", 231: "Dark Magician Girl", 232: "Edge Imp", 233: "Zefra",
    234: "Melodious Maestra", 235: "Ritual Beast Ulti", 236: "Stellarknight",
    237: "Void", 238: "Performage", 239: "Dracoslayer", 240: "Igknight",
    241: "Aroma", 242: "Empowered Warrior", 243: "Aether", 245: "Aquaactress",
    246: "Aquarium", 247: "Black Luster Soldier", 248: "Majespecter",
    249: "Graydle", 250: "Kozmo", 251: "Kaiju", 252: "Speedroid",
    253: "PSY-Frame", 254: "Red Dragon Archfiend", 255: "Paleozoic",
    256: "Dante", 257: "Buster Blader", 258: "Destruction Sword", 259: "Dinomist",
    260: "Shiranui", 261: "Dracoverlord", 262: "Exodia", 263: "The Phantom Knights",
    264: "Phantom", 265: "Super Quant", 266: "Super Quantum", 267: "Super Quantal Mech Beast",
    268: "Blue-Eyes", 269: "Utopia Ray", 270: "Lunalight", 271: "Amorphage",
    272: "Celtic Guard", 273: "Magician Girl", 274: "Dark Magician", 275: "Metalfoes",
    276: "Triamid", 277: "Assault Blackwing", 278: "Cubic", 279: "Chaos",
    280: "Cyber Angel", 281: "Cipher", 282: "Flower Cardian", 283: "Silent Swordsman",
    284: "Silent Magician", 285: "Magnet Warrior", 286: "Dark Magician", 287: "Kuriboh",
    288: "Crystron", 289: "Chemicritter", 290: "Apoqliphort", 291: "Subterror",
    292: "Subterror Behemoth", 293: "SPYRAL", 294: "SPYRAL GEAR",
    295: "Abyss Actor", 296: "Abyss Script", 297: "Darklord", 298: "Windwitch",
    299: "Zoodiac", 300: "Pendulum Dragon", 301: "SPYRAL MISSION",
    302: "Predaplant", 303: "Predap", 304: "Superheavy Samurai Soul", 305: "Invoked",
    306: "Xyz Dragon", 307: "Synchro Dragon", 308: "Fusion Dragon", 309: "Pendulumgraph",
    310: "Skyscraper", 311: "Magician", 312: "Lyrilusc", 313: "Supreme King Gate",
    314: "Supreme King Dragon", 315: "True Draco / True King", 316: "Phantasm Spiral",
    317: "Pendulum", 318: "Gandora", 319: "Trickstar", 320: "Gouki", 321: "World Chalice",
    322: "World Legacy", 323: "Clear Wing", 324: "Starving Venom", 325: "Cyberdark",
    326: "Bonding", 327: "Code Talker", 328: "Rokket", 329: "Altergeist",
    330: "Krawler", 331: "Metaphys", 332: "Vendread", 333: "F.A.", 334: "Magical Musket",
    335: "The Weather", 336: "Parshath", 337: "Secret Six Samurai", 338: "Tindangle",
    339: "Mekk-Knight", 340: "Mythical Beast", 341: "Evolution Pill", 342: "Borrel",
    343: "Relinquished", 344: "Armed Dragon", 345: "Ancient Gear",
    346: "Knightmare", 347: "Elementsaber", 348: "Elemental Lord", 349: "Fur Hire",
    350: "Sky Striker Ace", 351: "Sky Striker", 352: "Crusadia", 353: "Impcantation",
    354: "Blue-Eyes / Chaos", 355: "Fairy Tale", 356: "Cynet", 357: "Salamangreat",
    358: "Dinowrestler", 359: "Orcust", 360: "Thunder Dragon", 361: "Forbidden",
    362: "Danger!", 363: "Photon", 364: "Nephthys", 365: "Prank-Kids", 366: "Mayakashi",
    367: "Valkyrie", 368: "Shiranui Spectralsword", 369: "Neo Space", 370: "Harpie Support",
    371: "Cyber Angel Ritual", 372: "Rose Dragon", 373: "The Agent", 374: "Six Samurai Support",
    375: "Smile", 376: "Assault Mode", 377: "Time Thief", 378: "Infinitrack",
    379: "Witchcrafter", 380: "Evil Eye", 381: "Endymion", 382: "Marincess",
    383: "Tenyi", 384: "Simorgh", 385: "Battlewasp", 386: "Spirit Message",
    387: "Evil HERO", 388: "Unchained", 389: "Unchained Soul", 391: "Mathmech",
    392: "Dragonmaid", 393: "Generaider", 394: "@Ignister", 395: "A.I.",
    396: "Ancient Warriors", 397: "Megalith", 398: "Palladium Oracle", 399: "Onomat",
    400: "Utopic Future", 401: "Black Rose", 402: "Rebellion", 405: "Beast King Barbaros",
    412: "Phantasm", 413: "Sacred Beast", 414: "Spiral Spear Strike", 417: "Potan",
}


def find_game_directory():
    for root in steam_roots():
        apps = root / "steamapps"
        libraries = [apps]
        try:
            raw = (apps / "libraryfolders.vdf").read_text(encoding="utf-8-sig")
            libraries.extend(
                Path(path.replace("\\\\", "\\")) / "steamapps"
                for path in re.findall(r'"path"\s+"([^"]+)"', raw)
            )
        except OSError:
            pass
        for library in dict.fromkeys(libraries):
            install_name = INSTALL_DIRECTORY
            try:
                manifest = (library / f"appmanifest_{APP_ID}.acf").read_text(encoding="utf-8-sig")
                match = re.search(r'"installdir"\s+"([^"]+)"', manifest)
                if match:
                    install_name = match[1]
            except OSError:
                pass
            directory = library / "common" / install_name
            if (directory / f"{ARCHIVE_NAME}.dat").is_file():
                return directory
    return None


class GameArchive:
    def __init__(self, directory):
        self.path = directory / f"{ARCHIVE_NAME}.dat"
        self.entries = {}
        offset = 0
        toc = directory / f"{ARCHIVE_NAME}.toc"
        lines = toc.read_text(encoding="utf-8-sig").splitlines()
        if not lines or lines[0] != "UT":
            raise ValueError("Unrecognized Link Evolution archive header")
        for line in lines[1:]:
            size, name_length, name = line.strip().split(maxsplit=2)
            if len(name) != int(name_length, 16):
                raise ValueError("Unrecognized Link Evolution archive entry")
            size = int(size, 16)
            self.entries[name.replace("\\", "/").lower()] = (offset, size)
            offset += (size + 3) & ~3
        if self.path.stat().st_size < offset:
            raise ValueError("Truncated Link Evolution archive")

    def read_bytes(self, offset, length):
        with self.path.open("rb") as stream:
            stream.seek(offset)
            data = stream.read(length)
        if len(data) != length:
            raise ValueError("Truncated Link Evolution archive entry")
        return data

    def read(self, entry):
        return self.read_bytes(*self.entries[entry])

    @cached_property
    def busts(self):
        try:
            return dict(self.members("busts.zib"))
        except ARCHIVE_ERRORS:
            return {}

    def members(self, entry):
        base, size = self.entries[entry]
        with self.path.open("rb") as stream:
            stream.seek(base)
            index = 0
            while index + 64 <= size:
                offset, length, name = struct.unpack(">II56s", stream.read(64))
                if offset == 0 and length == 0:
                    return
                # Short-offset ZIB archives store the first member's offset one byte ahead.
                if index == 0:
                    offset -= 1
                if offset < index + 64 or offset + length > size:
                    raise ValueError("Invalid Link Evolution ZIB member")
                yield name.split(b"\0", 1)[0].decode("ascii").lower(), (base + offset, length)
                index += 64
        raise ValueError("Missing Link Evolution ZIB terminator")


def portrait_source(entries, busts, character):
    file = f"{character}_neutral.png"
    return busts.get(file) or entries.get(f"pdui/dialog_chars/{file}")


def text_at(data, offset, encoding="utf-16-le"):
    width = 2 if encoding == "utf-16-le" else 1
    if not 0 <= offset < len(data):
        raise ValueError("Invalid Link Evolution text offset")
    end = data.index(b"\0" * width, offset)
    while (end - offset) % width:
        end = data.index(b"\0" * width, end + 1)
    return data[offset:end].decode(encoding)


def indexed(sequence, index, default=""):
    return sequence[index] if index < len(sequence) else default


def table_rows(data, layout):
    count, = struct.unpack_from("<Q", data)
    end = 8 + count * layout.size
    if end > len(data):
        raise ValueError("Incomplete Link Evolution table")
    return layout.iter_unpack(memoryview(data)[8:end])


def load_characters(archive):
    characters = archive.read("main/chardata_e.bin")
    records = {}
    portraits = {}
    for row in table_rows(characters, struct.Struct("<6i4q")):
        character_id, series, challenge_deck_id = row[:3]
        if character_id in records:
            raise ValueError("Duplicate Link Evolution character ID")
        records[character_id] = {
            "name": text_at(characters, row[8]),
            "series": series,
            "challenge_deck_id": challenge_deck_id,
        }
        try:
            asset = text_at(characters, row[7], "ascii").lower()
        except ValueError:
            continue
        if asset and (source := portrait_source(archive.entries, archive.busts, asset)):
            portraits[character_id] = source
    return records, portraits


def load_campaign_duels(archive, characters):
    data = archive.read("main/dueldata_e.bin")
    series_rows = {series: {} for series in range(len(SERIES))}
    duel_ids = set()
    for row in table_rows(data, struct.Struct("<11i6q")):
        duel_id, series, display_index, player, opponent, player_deck, opponent_deck = row[:7]
        if series not in series_rows or display_index <= 0:
            continue
        if duel_id in duel_ids or display_index in series_rows[series]:
            raise ValueError("Duplicate Link Evolution campaign duel")
        duel_ids.add(duel_id)
        series_rows[series][display_index] = {
            "duel_id": duel_id,
            "name": text_at(data, row[14]),
            "description": text_at(data, row[15]),
            "tip": text_at(data, row[16]),
            "protagonist": characters.get(player, {}).get("name", ""),
            "protagonist_id": player,
            "protagonist_deck_id": player_deck,
            "opponent": characters.get(opponent, {}).get("name", ""),
            "opponent_id": opponent,
            "opponent_deck_id": opponent_deck,
            "display_index": display_index,
        }

    # Progress is stored in contiguous campaign slots in display order.
    # VRAINS skips display indices 12 and 18 while still using 28 save slots.
    return {
        series: {slot: row for slot, (_, row) in enumerate(sorted(rows.items()), start=1)}
        for series, rows in series_rows.items()
    }


def load_campaign(archive):
    try:
        characters, portraits = load_characters(archive)
    except ARCHIVE_ERRORS:
        characters, portraits = {}, {}
    return load_campaign_duels(archive, characters), portraits


def read_cards(archive):
    props = archive.read("bin/card_prop.bin")
    passcodes = archive.read("bin/card_pass.bin")
    indices = archive.read("bin/card_indx_e.bin")
    names = archive.read("bin/card_name_e.bin")
    descriptions = archive.read("bin/card_desc_e.bin")
    cards = {}
    records = enumerate(struct.iter_unpack("<2I", props))
    card_indices = {}
    for index, (identity, traits) in records:
        card_id = identity & 0x3FFF
        kind = (traits >> 1) & 63
        if not card_id or not traits & 1 or kind == 10:
            continue
        name_at, desc_at = struct.unpack_from("<2I", indices, index * 8)
        passcode, = struct.unpack_from("<I", passcodes, index * 4)
        card_type = {13: "spell", 14: "trap"}.get(kind, "monster")
        monster = card_type == "monster"
        subtypes = (MONSTER_KINDS.get(kind, ()) if monster
                    else (indexed(SPELL_SUBTYPES, (traits >> 15) & 7, "normal"),))
        is_link = "link" in subtypes
        is_xyz = "xyz" in subtypes
        printed_value = (traits >> 11) & 15
        attack = (identity >> 14) & 511
        defense = (identity >> 23) & 511
        has_defense = monster and not is_link
        arrow_mask = defense & 255 if is_link else 0
        arrows = ([direction for bit, direction in enumerate(LINK_ARROWS) if arrow_mask & (1 << bit)]
                  if is_link and defense == arrow_mask and arrow_mask.bit_count() == printed_value else [])
        cards[card_id] = {
            "id": card_id,
            "name": text_at(names, name_at),
            "description": text_at(descriptions, desc_at),
            "type": card_type,
            "subtype": subtypes[0] if subtypes else None,
            "subtypes": list(subtypes),
            "kind_id": kind,
            "attribute": indexed(ATTRIBUTES, (traits >> 7) & 15),
            "attack": attack * 10 if monster and attack <= 500 else None,
            "defense": defense * 10 if has_defense and defense <= 500 else None,
            "attack_state": "variable" if monster and attack == 511 else "known" if monster and attack <= 500 else "na",
            "defense_state": "variable" if has_defense and defense == 511 else "known" if has_defense and defense <= 500 else "na",
            "level": printed_value if monster and not (is_link or is_xyz) else None,
            "rank": printed_value if is_xyz else None,
            "link": printed_value if is_link else None,
            "scale": (traits >> 23) & 15 if "pendulum" in subtypes else None,
            "arrows": arrows,
            "race": indexed(RACES, (traits >> 18) & 31) if monster else "",
            "passcode": passcode or None,
            "archetypes": [],
            "related": [],
            "packs": [],
            "extra": not EXTRA_KINDS.isdisjoint(subtypes),
            "image": image_id(card_id, passcode) is not None,
        }
        card_indices[card_id] = index
    return cards, card_indices, len(props) // 8


def read_ydc(data, *, headers=(STARTER_YDC_HEADER,)):
    # Serialized .ydc files have an eight-byte header, followed by three
    # independent counted lists of 16-bit card IDs (Main, Extra, Side).
    header, = struct.unpack_from("<Q", data)
    if header not in headers:
        raise ValueError("Unrecognized Link Evolution YDC header")
    sections = []
    offset = 8
    for capacity in (60, 15, 15):
        count, = struct.unpack_from("<H", data, offset)
        if count > capacity:
            raise ValueError("Invalid Link Evolution YDC card count")
        offset += 2
        sections.append(struct.unpack_from(f"<{count}H", data, offset))
        offset += 2 * count
    if offset != len(data) or not sections[0] or any(0 in section for section in sections):
        raise ValueError("Invalid Link Evolution YDC contents")
    return sections


def load_duelist_decks(archive, cards):
    definitions = archive.read("main/deckdata_e.bin")
    try:
        members = dict(archive.members("decks.zib"))
    except ARCHIVE_ERRORS:
        members = {}
    decks = {}
    for row in table_rows(definitions, struct.Struct("<6i4q")):
        deck_id, _, _, _, owner_id = row[:5]
        if deck_id in decks:
            raise ValueError("Duplicate Link Evolution deck ID")
        name = text_at(definitions, row[7])
        main = extra = side = None
        try:
            filename = text_at(definitions, row[6], "ascii").casefold() + ".ydc"
            sections = read_ydc(archive.read_bytes(*members[filename]), headers=CATALOG_YDC_HEADERS)
            main_ids, extra_ids, side_ids = sections
            if (len(main_ids) < 40
                    or any(card_id not in cards for section in sections for card_id in section)
                    or any(cards[card_id]["extra"] for card_id in main_ids)
                    or any(not cards[card_id]["extra"] for card_id in extra_ids)):
                raise ValueError("Invalid Link Evolution catalog deck composition")
            main, extra, side = main_ids, extra_ids, side_ids
        except ARCHIVE_ERRORS:
            pass
        decks[deck_id] = {
            "id": deck_id, "name": name, "owner_id": owner_id,
            "main": main, "extra": extra, "side": side,
            "status": "available" if main is not None else "unavailable",
        }
    return decks


def load_starter_inventory(archive, cards):
    counts = Counter()
    loaded = 0
    try:
        definitions = archive.read("main/deckdata_e.bin")
        rows = {row[0]: row for row in table_rows(definitions, struct.Struct("<6i4q"))
                if row[0] in STARTER_DECK_IDS}
        members = dict(archive.members("decks.zib"))
    except (OSError, KeyError, ValueError, struct.error):
        return {}, "unavailable"
    for deck_id in STARTER_DECK_IDS:
        try:
            name = text_at(definitions, rows[deck_id][6], "ascii").casefold()
            sections = read_ydc(archive.read_bytes(*members[f"{name}.ydc"]))
        except (OSError, KeyError, ValueError, struct.error):
            continue
        ids = Counter(card_id for section in sections for card_id in section)
        counts.update({card_id: count for card_id, count in ids.items() if card_id in cards})
        if set(ids).issubset(cards):
            loaded += 1
    status = ("complete" if loaded == len(STARTER_DECK_IDS)
              else "partial" if counts else "unavailable")
    return dict(counts), status


def load_restrictions(archive, cards):
    data = archive.read("bin/pd_limits.bin")
    restrictions = {}
    offset = 0
    for label in ("forbidden", "limited", "semi-limited"):
        count, = struct.unpack_from("<H", data, offset)
        ids = struct.unpack_from(f"<{count}H", data, offset + 2)
        if len(set(ids)) != count or set(ids) & restrictions.keys():
            raise ValueError("Invalid Link Evolution restriction list")
        restrictions.update(dict.fromkeys(ids, label))
        offset += 2 + count * 2
    if offset != len(data):
        raise ValueError("Invalid Link Evolution restriction length")
    for card_id, card in cards.items():
        card["restriction"] = restrictions.get(card_id, "unlimited")


def load_functions(archive, cards, card_indices, count):
    data = archive.read("bin/card_genre.bin")
    if len(data) != count * 8:
        raise ValueError("Invalid Link Evolution card function table")
    for card_id, index in card_indices.items():
        bits, = struct.unpack_from("<Q", data, index * 8)
        cards[card_id]["genre_mask"] = f"{bits:016x}"
        cards[card_id]["functions"] = [label for label, mask in CARD_FUNCTIONS.items() if bits & mask]


def load_relationships(archive, cards, card_indices, count):
    data = archive.read("bin/tagdata.bin")
    tag_data = archive.read("bin/taginfo_e.bin")
    tag_count, = struct.unpack_from("<I", tag_data)
    exact_tags = {
        tag for tag in range(tag_count)
        if struct.unpack_from("<H", tag_data, 4 + tag * 52)[0] == 0
    }
    relation_start = count * 8
    for card_id, index in card_indices.items():
        offset, total = struct.unpack_from("<2I", data, index * 8)
        first = relation_start + offset * 4
        last = first + total * 4
        if last > len(data):
            raise ValueError("Truncated Link Evolution card relationships")
        related = [
            (other, tag not in exact_tags)
            for other, tag in struct.iter_unpack("<2H", data[first:last])
            if other in cards and other != card_id
        ]
        related.sort(key=lambda relation: relation[1])
        cards[card_id]["related"] = list(dict.fromkeys(other for other, _ in related))

    data = archive.read("bin/card_named.bin")
    groups, members = struct.unpack_from("<2H", data)
    member_start = 4 + groups * 4
    if len(data) != member_start + members * 2:
        raise ValueError("Truncated Link Evolution archetypes")
    for group in range(groups):
        offset, length = struct.unpack_from("<2H", data, 4 + group * 4)
        if offset + length > members:
            raise ValueError("Invalid Link Evolution archetype")
        label = GROUP_LABELS.get(group, f"#{group}")
        for member in range(offset, offset + length):
            card_id, = struct.unpack_from("<H", data, member_start + member * 2)
            if card_id in cards:
                labels = cards[card_id]["archetypes"]
                if label not in labels:
                    labels.append(label)


def load_packs(archive, cards):
    definitions = archive.read("main/packdefdata_e.bin")
    members = dict(archive.members("packs.zib"))
    count, = struct.unpack_from("<Q", definitions)
    packs = []
    for row in range(count):
        pack_id, series, price, kind, code_at, name_at, _ = struct.unpack_from(
            "<4i3q", definitions, 8 + row * 40
        )
        if kind != 82:
            continue
        code = text_at(definitions, code_at, "ascii")
        offset, length = members[f"packdata_{code}.bin"]
        data = archive.read_bytes(offset, length)
        common, rare = struct.unpack_from("<2H", data)
        if (common + rare) * 2 + 4 != length:
            raise ValueError("Truncated Link Evolution pack")
        ids = [item for item, in struct.iter_unpack("<H", data[4:])]
        pool = sorted(set(ids) & cards.keys())
        packs.append({
            "id": pack_id,
            "code": code,
            "name": text_at(definitions, name_at),
            "price": price,
            "cards": pool,
            "rare": sorted(set(ids[common:]) & cards.keys()),
            "common_pool": ids[:common],
            "rare_pool": ids[common:],
            "series": SERIES[series][0],
            "series_index": series,
            "shop_bit": pack_id if 1 <= pack_id <= 23 else None,
        })
        for card_id in pool:
            cards[card_id]["packs"].append(pack_id)
    return packs


class Catalog:
    def __init__(self):
        self.cards = {}
        self.packs = []
        self.campaign = {}
        self.archive = None
        self.characters = {}
        self.character_portraits = {}
        self.duelist_decks = {}
        self.source_directory = None
        self.game_dir = None
        self.starter_owned = {}
        self.starter_status = "unavailable"
        self.status = "missing"
        self.language = None

    @cached_property
    def gallery(self):
        return build_gallery(self)

    @classmethod
    def load(cls, game_dir=None):
        catalog = cls()
        directory = Path(game_dir) if game_dir else find_game_directory()
        if directory is None:
            return catalog
        catalog.source_directory = directory
        try:
            archive = GameArchive(directory)
            cards, card_indices, count = read_cards(archive)
            load_relationships(archive, cards, card_indices, count)
            packs = load_packs(archive, cards)
        except (OSError, KeyError, ValueError, struct.error, IndexError):
            catalog.status = "unavailable"
            return catalog

        catalog.cards = cards
        catalog.packs = packs
        catalog.archive = archive
        catalog.game_dir = directory
        catalog.starter_owned, catalog.starter_status = load_starter_inventory(archive, cards)
        try:
            load_restrictions(archive, cards)
        except (OSError, KeyError, ValueError, struct.error):
            pass
        try:
            load_functions(archive, cards, card_indices, count)
        except (OSError, KeyError, ValueError, struct.error):
            pass
        try:
            catalog.characters, catalog.character_portraits = load_characters(archive)
        except ARCHIVE_ERRORS:
            pass
        try:
            catalog.campaign = load_campaign_duels(archive, catalog.characters)
        except ARCHIVE_ERRORS:
            pass
        try:
            catalog.duelist_decks = load_duelist_decks(archive, cards)
        except ARCHIVE_ERRORS:
            pass
        catalog.language = "pt" if cards.get(4007, {}).get("name", "").startswith("Dragão") else "en"
        catalog.status = "available"
        return catalog
