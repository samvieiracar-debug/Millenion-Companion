"""Apply bounded save edits through the verified Link Evolution Steam session."""

from contextlib import contextmanager
from ctypes import byref, c_size_t, c_void_p, create_string_buffer, create_unicode_buffer, sizeof
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import os
import struct
import time
from ctypes import wintypes

from save_reader import APP_ID, SIZE, read_stable, save_crc, steam_roots, verify_save


# Exact Steam build 4815132. RVAs verified against the installed executable and Lotd LE v2.
GAME_SHA256 = "66111c28a79a557f9bf0ac4cda78bb37f8bedcc44596cc6dca68c432bf6b21a1"
SAVE_TREE_RVA = 0x2924010
SAVE_STATE_RVA = 0x2924148
UI_CORE_RVA = 0x29275D8
MAIN_MENU = 8
CAMPAIGN_SERIES = 41
CAMPAIGN_DUEL_SELECTION = 42
SAVE_SCREENS = frozenset((MAIN_MENU, CAMPAIGN_SERIES, CAMPAIGN_DUEL_SELECTION))
SESSION_FIELDS = ((16, 20), (0x1B70, 0x1B78))
ERROR_TEXT = {
    "waiting_menu": "Aguardando o jogo ficar pronto para gravar.",
    "incompatible": "Esta sessão do jogo não pôde ser reconhecida para salvar.",
    "profile_changed": "O perfil aberto na Steam é diferente do perfil deste save.",
    "save_uncertain": "O jogo ainda não confirmou a gravação. Confira o resultado antes de tentar de novo.",
}


class SessionError(Exception):
    def __init__(self, code, *, backup=None):
        self.code = code
        self.backup = backup
        super().__init__(ERROR_TEXT[code])


@lru_cache(maxsize=4)
def executable_hash(path, modified, size):
    with open(path, "rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(256 * 1024), b""):
            digest.update(block)
        return digest.hexdigest()


def active_steam_save(save):
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as key:
            user = winreg.QueryValueEx(key, "ActiveUser")[0]
    except (ImportError, OSError):
        return False
    if not isinstance(user, int) or user <= 0:
        return False
    relative = Path("userdata") / str(user & 0xFFFFFFFF) / APP_ID / "remote" / "savegame.dat"
    return any((root / relative).resolve() == Path(save).resolve() for root in steam_roots())


@contextmanager
def process_memory(pid, *, writable):
    from ctypes import WinDLL
    kernel = WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, wintypes.LPDWORD
    )
    kernel.K32EnumProcessModulesEx.argtypes = (
        wintypes.HANDLE, c_void_p, wintypes.DWORD, wintypes.LPDWORD, wintypes.DWORD
    )
    for operation in (kernel.ReadProcessMemory, kernel.WriteProcessMemory):
        operation.argtypes = (wintypes.HANDLE, c_void_p, c_void_p, c_size_t, c_void_p)
        operation.restype = wintypes.BOOL
    handle = kernel.OpenProcess(0x410 | (0x28 if writable else 0), False, pid)
    if not handle:
        raise SessionError("incompatible")
    try:
        path_buffer = create_unicode_buffer(32768)
        length = wintypes.DWORD(len(path_buffer))
        module = c_void_p()
        needed = wintypes.DWORD()
        if not (kernel.QueryFullProcessImageNameW(handle, 0, path_buffer, byref(length))
                and kernel.K32EnumProcessModulesEx(handle, byref(module), sizeof(module), byref(needed), 3)
                and module.value is not None):
            raise SessionError("incompatible")

        def read(address, count):
            buffer = create_string_buffer(count)
            transferred = c_size_t()
            if not kernel.ReadProcessMemory(handle, address, buffer, count, byref(transferred)) or transferred.value != count:
                raise OSError("Não foi possível ler a sessão do jogo.")
            return buffer.raw

        def write(address, data):
            transferred = c_size_t()
            buffer = create_string_buffer(data)
            if not kernel.WriteProcessMemory(handle, address, buffer, len(data), byref(transferred)) or transferred.value != len(data):
                raise OSError("O jogo não confirmou a alteração em memória.")

        yield Path(path_buffer.value), module.value, read, write
    finally:
        kernel.CloseHandle(handle)


class LiveSave:
    def __init__(self, base, read, write):
        self.base, self.read, self.write = base, read, write

    def number(self, address, format):
        return struct.unpack(format, self.read(address, struct.calcsize(format)))[0]

    def pointer(self, address):
        value = self.number(address, "<Q")
        if not 0x10000 < value < 0x800000000000:
            raise OSError("Ponteiro do jogo indisponível.")
        return value

    def screen_state(self):
        core = self.pointer(self.pointer(self.base + UI_CORE_RVA) + 496)
        table = self.pointer(core + 856)
        index = self.number(core + 852, "<i")
        if not 0 <= index < 128:
            raise OSError("Estado de menu desconhecido.")
        return self.number(table + 48 * index, "<i")

    def addresses(self):
        tree = self.base + SAVE_TREE_RVA
        key = self.number(tree + 176, "<i")
        root = self.pointer(tree)
        node = self.pointer(root + 8)
        match = root
        for _ in range(64):
            if self.number(node + 25, "<B"):
                break
            if self.number(node + 32, "<i") >= key:
                match = node
                node = self.pointer(node)
            else:
                node = self.pointer(node + 16)
        else:
            raise OSError("A árvore de saves do jogo não convergiu.")
        if match != root and key < self.number(match + 32, "<i"):
            match = root
        session = self.pointer(match + 40)
        data = self.pointer(self.pointer(session + 80) + 10208)
        return data, self.pointer(self.base + SAVE_STATE_RVA)

    def current(self, expected):
        try:
            # Campaign browsing loads neither a duel deck nor the shop inventory.
            # Recheck the same screen and save pointers across both reads.
            screen = self.screen_state()
            if screen not in SAVE_SCREENS:
                raise SessionError("waiting_menu")
            data, flags = self.addresses()
            actual = self.read(data, SIZE)
            if (actual != self.read(data, SIZE)
                    or (data, flags) != self.addresses()
                    or screen != self.screen_state()):
                raise SessionError("waiting_menu")
        except OSError as error:
            raise SessionError("waiting_menu") from error
        # The engine builds the CRC on save. Its session counter and last played
        # markers may already have advanced before the file has been written.
        comparable = bytearray(actual)
        for start, end in ((12, 16), *SESSION_FIELDS):
            comparable[start:end] = expected[start:end]
        if comparable != expected:
            raise SessionError("waiting_menu")
        return data, flags, actual

    def projected(self, original, updated):
        _, _, active = self.current(original)
        result = bytearray(updated)
        for start, end in SESSION_FIELDS:
            result[start:end] = active[start:end]
        struct.pack_into("<I", result, 12, save_crc(result))
        return bytes(result)

    def confirmed_snapshot(self, digest):
        """Return a signed copy only when the known opening matches the active save."""
        try:
            address, _ = self.addresses()
            first = self.read(address, SIZE)
            actual = self.read(address, SIZE)
        except OSError:
            return None
        if session_digest(first) != digest or session_digest(actual) != digest:
            return None
        signed = bytearray(actual)
        struct.pack_into("<I", signed, 12, save_crc(signed))
        return bytes(signed)

    def apply(self, original, updated, ranges):
        verify_save(original)
        verify_save(updated)
        data_address, flags, active = self.current(original)
        patches = []
        for start, end in ranges:
            index = start
            while index < end:
                if original[index] == updated[index]:
                    index += 1
                    continue
                first = index
                while index < end and original[index] != updated[index]:
                    index += 1
                patches.append((first, updated[first:index]))
        expected = bytearray(active)
        for offset, data in patches:
            expected[offset:offset + len(data)] = data
        struct.pack_into("<I", expected, 12, save_crc(expected))
        if expected != updated:
            raise SessionError("waiting_menu")
        if not patches:
            return
        # At a verified browsing screen, submit only the changed bytes to the
        # engine's ordinary save mechanism. The game owns writing the file.
        try:
            for offset, data in patches:
                self.write(data_address + offset, data)
            self.write(flags + 88, b"\x00")
            self.write(flags + 112, struct.pack("<i", 2))
            self.write(flags + 92, struct.pack("<i", 1))
        except OSError as error:
            raise SessionError("save_uncertain") from error


@contextmanager
def open_session(pid, save, game_dir, *, writable=False):
    if os.name != "nt" or not isinstance(pid, int) or game_dir is None:
        raise SessionError("incompatible")
    if not active_steam_save(save):
        raise SessionError("profile_changed")
    with process_memory(pid, writable=writable) as (image, base, read, write):
        try:
            image = image.resolve()
            info = image.stat()
            matches = (image.name.casefold() == "yugioh.exe" and image.parent == Path(game_dir).resolve()
                       and executable_hash(image, info.st_mtime_ns, info.st_size) == GAME_SHA256)
        except OSError as error:
            raise SessionError("incompatible") from error
        if not matches:
            raise SessionError("incompatible")
        yield LiveSave(base, read, write)


def session_digest(data):
    stable = bytearray(data)
    for start, end in ((12, 16), *SESSION_FIELDS):
        stable[start:end] = bytes(end - start)
    return sha256(stable).hexdigest()


def wait_for_save(save, updated, timeout=4, *, ranges=None):
    expected = session_digest(updated) if ranges is None else None
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            current, _, digest = read_stable(save)
            verify_save(current)
        except (OSError, ValueError):
            pass
        else:
            matches = (session_digest(current) == expected if ranges is None else
                       all(current[start:end] == updated[start:end] for start, end in ranges))
            if matches:
                return digest
        time.sleep(.12)
    raise SessionError("save_uncertain")
