"""Read-only parser for the Steam 44,008-byte LOTD: Link Evolution save."""
import hashlib
import os
import struct
from pathlib import Path
from datetime import datetime, timezone
from zlib import crc32

APP_ID = '1150640'
SIZE = 44008
CARD_OFFSET = 0x5DC8
CARD_CAPACITY = 20000
DECK_OFFSET = 0x37C8
DECK_SLOT_SIZE = 0x130
DECK_SLOT_COUNT = 32
REAL_CARDS = 10027
MAX_DECK_AVATAR_ID = 191
SERIES = [('Yu-Gi-Oh!', 32), ('GX', 32), ("5D's", 32), ('ZEXAL', 26), ('ARC-V', 33), ('VRAINS', 28)]
MODES = ['campaign', 'campaign_normal', 'campaign_reverse', 'challenge', 'multiplayer', 'multiplayer_1v1', 'multiplayer_tag', 'ranked', 'player_match', 'battle_pack', 'battle_pack_1', 'battle_pack_2', 'battle_pack_3']
STAT_KEYS = ([f'{s}_games' for s in MODES] + [f'{s}_wins' for s in MODES] + [
    'match_wins','non_match_wins','normal_summons','tribute_summons','ritual_summons','fusion_summons',
    'xyz_summons','synchro_summons','pendulum_summons','total_damage','battle_damage','direct_damage',
    'effect_damage','reflected_damage','chains_activated','decks_created','cards_won_campaign'])

def now():
    return datetime.now(timezone.utc).isoformat()

def steam_roots():
    home = Path.home()
    roots = [home/'.steam/steam', home/'.local/share/Steam', home/'.var/app/com.valvesoftware.Steam/.local/share/Steam',
             Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'))/'Steam',
             Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'Steam']
    if os.environ.get('STEAM_PATH'):
        roots.insert(0, Path(os.environ['STEAM_PATH']))
    try:
        import winreg
        for root, key, value in [(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                                  (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath')]:
            try:
                with winreg.OpenKey(root, key) as reg:
                    roots.insert(0, Path(winreg.QueryValueEx(reg, value)[0]))
            except OSError:
                pass
    except ImportError:
        pass
    return list(dict.fromkeys(root.resolve() for root in roots))


def discover_saves():
    found = {}
    for root in steam_roots():
        try:
            for candidate in (root/'userdata').glob(f'*/{APP_ID}/remote/savegame.dat'):
                try:
                    if candidate.is_file():
                        found[candidate.resolve()] = candidate.stat().st_mtime_ns
                except OSError:
                    continue
        except OSError:
            pass
    return sorted(found, key=found.__getitem__, reverse=True)

def bit_ids(data, length=None):
    return [i for i in range(length if length is not None else len(data)*8) if data[i//8] & (1<<(i%8))]

def save_crc(data):
    # Link Evolution clears the CRC field and omits the final complement.
    return crc32(data[:12] + bytes(4) + data[16:]) ^ 0xFFFFFFFF


def verify_save(data):
    if len(data) != SIZE or struct.unpack_from('<III', data) != (0x54CE29F9,0x04ABE802,SIZE):
        raise ValueError('Formato diferente ou gravação incompleta (esperado Link Evolution Steam, 44.008 bytes).')
    if struct.unpack_from('<I', data, 12)[0] != save_crc(data):
        raise ValueError('A assinatura do save é inválida. Salve no jogo e tente novamente.')


def parse_deck_slot(data, slot):
    if not data[0x12C]:
        return None
    name = data[:64].decode('utf-16-le', errors='replace').split('\0')[0]
    main, extra, side = struct.unpack_from('<3H', data, 0x42)
    ids = struct.unpack_from('<90H', data, 0x48)
    return {'slot': slot, 'name': name, 'main_count': main, 'extra_count': extra, 'side_count': side,
            'main': list(ids[:min(main, 60)]), 'extra': list(ids[60:60 + min(extra, 15)]),
            'side': list(ids[75:75 + min(side, 15)]), 'owner_id': struct.unpack_from('<H', data, 0x120)[0]}


def parse_save(data):
    verify_save(data)
    raw = data[CARD_OFFSET:CARD_OFFSET+CARD_CAPACITY]
    counts = [v&7 for v in raw]
    if any(v>3 for v in counts):
        raise ValueError('Contagem inválida de cartas; aguardando save estável.')
    cards = {str(i):v for i,v in enumerate(counts) if v}
    stats = dict(zip(STAT_KEYS,struct.unpack_from('<43Q',data,0x24)))
    def duel_summary(g,w):
        return dict(played=g,wins=w,non_wins=max(0,g-w),win_rate=round(100*w/g,2) if g else None)
    # Aggregate only disjoint top-level modes; avoid double-counting submodes.
    modes = {m:duel_summary(stats[m+'_games'],stats[m+'_wins']) for m in MODES}
    totals = duel_summary(sum(modes[m]['played'] for m in ('campaign','challenge','multiplayer')),sum(modes[m]['wins'] for m in ('campaign','challenge','multiplayer')))
    campaign=[]
    for si,(name,n) in enumerate(SERIES):
        base=0x1B78+si*1208
        duels=[]
        for i in range(1,n+1):
            a,b,dp=struct.unpack_from('<3i',data,base+8+i*24)
            duels.append({'index':i,'state':a,'reverse_state':b,'last_dp':dp})
        campaign.append({'series':name,'total':n,'completed':sum(d['state']==3 for d in duels),'reverse_completed':sum(d['reverse_state']==3 for d in duels),'duels':duels})
    decks=[]
    for i in range(DECK_SLOT_COUNT):
        base = DECK_OFFSET + i * DECK_SLOT_SIZE
        deck = parse_deck_slot(data[base:base + DECK_SLOT_SIZE], i + 1)
        if deck is not None:
            decks.append(deck)
    shop,battle=struct.unpack_from('<2I',data,0x1B58)
    tutorials,content=struct.unpack_from('<2I',data,0x1B68)
    challenges=struct.unpack_from('<700i',data,0x1010)
    challenge_states={str(i):v for i,v in enumerate(challenges) if v}
    battle_packs=[]
    for i,label in enumerate(['Draft: Epic Dawn','Sealed: Epic Dawn','Draft: War of the Giants','Sealed: War of the Giants','Draft: War of the Giants Round 2']):
        base=0x344+i*644
        if data[base+1]==1:
            battle_packs.append({'slot':i,'type':label,'main_count':data[base+0x6B],'extra_count':data[base+0x6D],'side_count':data[base+0x6F]})
    return {'dp':struct.unpack_from('<q',data,0xFE8)[0], 'collection':{'distinct':len(cards),'copies':sum(cards.values()),'total_catalog':REAL_CARDS,'owned':cards},
            'stats':stats,'duels':{'total':totals,'modes':modes},'campaign':campaign,'decks':decks,
            'unlocks':{'avatars':bit_ids(data[0xFF0:0x1010],MAX_DECK_AVATAR_ID + 1),'recipes':bit_ids(data[0x1B00:0x1B58],700),'shop_pack_bits':bit_ids(shop.to_bytes(4,'little')),'battle_pack_bits':bit_ids(battle.to_bytes(4,'little')),'tutorial_flags':tutorials,'content_flags':content,'challenge_states':challenge_states},
            'battle_packs':battle_packs,'last_played':{'series_index':struct.unpack_from('<i',data,0x1B70)[0],'duel_index':struct.unpack_from('<i',data,0x1B74)[0]},
            'play_count':struct.unpack_from('<I',data,0x10)[0]}

def read_stable(path):
    a=path.stat()
    with path.open('rb') as f: data=f.read(SIZE+1)
    b=path.stat()
    if (a.st_mtime_ns,a.st_size)!=(b.st_mtime_ns,b.st_size):
        raise ValueError('Save sendo gravado; tentando novamente.')
    return data,b.st_mtime_ns,hashlib.sha256(data).hexdigest()
