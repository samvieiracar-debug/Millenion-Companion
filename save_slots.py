"""Guard a local, explicit save replacement and retain its previous bytes."""

import csv
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from threading import RLock
from uuid import uuid4

from save_reader import read_stable
from game_session import SessionError, open_session, session_digest, wait_for_save


class SaveWriteConflict(Exception):
    """The save cannot be replaced without a new confirmation."""


class GameRunning(SaveWriteConflict):
    """The game process has been detected."""

    def __init__(self, message, pid=None):
        self.pid = pid
        super().__init__(message)


_local_writes = RLock()


@contextmanager
def game_save_lock(save):
    """Serialize writes to this save across Companion processes on Windows."""
    if os.name != "nt":
        with _local_writes:
            yield
        return

    from ctypes import WinDLL, wintypes

    kernel = WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    canonical = os.path.normcase(str(Path(save).resolve()))
    key = sha256(canonical.encode("utf-8")).hexdigest()
    mutex = kernel.CreateMutexW(None, False, "Local\\MillenniumCompanion-Save-" + key)
    if not mutex:
        raise SaveWriteConflict("Não foi possível reservar o save para gravação.")
    try:
        # An abandoned mutex is acquired by the waiter. The caller revalidates the save.
        if kernel.WaitForSingleObject(mutex, 5000) not in (0, 0x80):
            raise SaveWriteConflict("Outra gravação está usando o save. Tente novamente.")
        try:
            yield
        finally:
            kernel.ReleaseMutex(mutex)
    finally:
        kernel.CloseHandle(mutex)


def verify_game_closed():
    if os.name != "nt":
        raise SaveWriteConflict("Grave pelo jogo no Windows ou baixe uma cópia do save.")
    tasklist = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tasklist.exe"
    try:
        result = subprocess.run(
            [str(tasklist), "/FI", "IMAGENAME eq YuGiOh.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, errors="replace", check=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise SaveWriteConflict("Não foi possível confirmar se o jogo está fechado. Baixe uma cópia do save.") from error
    games = [row for row in csv.reader(result.stdout.splitlines()) if row and row[0].casefold() == "yugioh.exe"]
    if games:
        pid = int(games[0][1]) if len(games) == 1 and len(games[0]) > 1 and games[0][1].isascii() and games[0][1].isdigit() else None
        raise GameRunning("Aguardando o jogo ficar pronto para gravar.", pid)


@contextmanager
def save_session(save, game_dir, *, writable=False, check=None):
    try:
        (check or verify_game_closed)()
    except GameRunning as running:
        if running.pid is None:
            raise
        with open_session(running.pid, save, game_dir, writable=writable) as session:
            yield session
    else:
        yield None


def discard_temporary(path):
    if path is not None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


def stage_file(parent, data, prefix):
    path = None
    try:
        with NamedTemporaryFile(dir=parent, prefix=prefix, suffix=".tmp", delete=False) as file:
            path = Path(file.name)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    except OSError:
        discard_temporary(path)
        raise
    return path


def apply_game_save(session, save, backup_directory, original, updated, version, ranges, *, receipt_id=None):
    if updated == original:
        return None, version
    if session is None:
        backup = replace_game_save(save, backup_directory, original, updated, version, receipt_id=receipt_id)
        return backup, sha256(updated).hexdigest()
    session.current(original)
    backup_directory.mkdir(parents=True, exist_ok=True)
    name = ("savegame-booster-" + receipt_id if receipt_id else
            datetime.now(timezone.utc).strftime("savegame-%Y%m%d-%H%M%SZ-") + uuid4().hex[:8]) + ".dat"
    backup = backup_directory / name
    staged = None
    try:
        if backup.exists():
            if backup.read_bytes() != original:
                raise SessionError("save_uncertain")
        else:
            staged = stage_file(backup_directory, original, ".backup-")
            staged.replace(backup)
        _, _, current = read_stable(save)
        if current != version:
            raise SessionError("waiting_menu")
        if receipt_id is None:
            try:
                session.apply(original, updated, ranges)
                return name, wait_for_save(save, updated, ranges=ranges)
            except SessionError as error:
                if error.code != "save_uncertain":
                    raise
                raise SessionError("save_uncertain", backup=name) from error
        session.apply(original, updated, ranges)
        try:
            return name, wait_for_save(save, updated, timeout=.85, ranges=ranges)
        except SessionError:
            if session.confirmed_snapshot(session_digest(updated)) is None:
                raise
            return name, None
    finally:
        discard_temporary(staged)


def replace_game_save(save, backup_directory, original, updated, expected_version, *, receipt_id=None):
    backup_directory.mkdir(parents=True, exist_ok=True)
    if receipt_id is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
        backup = backup_directory / f"savegame-{stamp}-{uuid4().hex[:8]}.dat"
    else:
        backup = backup_directory / f"savegame-booster-{receipt_id}.dat"
    existing_backup = receipt_id is not None and backup.exists()
    staged_backup = None
    staged_update = None
    replacing = False
    try:
        if not existing_backup or backup.read_bytes() != original:
            staged_backup = stage_file(backup_directory, original, ".backup-")
        staged_update = stage_file(save.parent, updated, ".companion-save-")
        if staged_backup is not None:
            staged_backup.replace(backup)
        verify_game_closed()
        try:
            _, _, current_version = read_stable(save)
        except (OSError, ValueError) as error:
            raise SaveWriteConflict("O save mudou durante a gravação. Confira o slot novamente.") from error
        if current_version != expected_version:
            raise SaveWriteConflict("O save mudou durante a gravação. Confira o slot novamente.")
        replacing = True
        try:
            staged_update.replace(save)
        except OSError:
            # Discard the backup only if the save still has the original bytes.
            try:
                _, _, current_version = read_stable(save)
            except (OSError, ValueError):
                pass
            else:
                replacing = current_version != expected_version
            raise
        return backup.name
    finally:
        discard_temporary(staged_backup)
        discard_temporary(staged_update)
        if not replacing and not existing_backup:
            discard_temporary(backup)
