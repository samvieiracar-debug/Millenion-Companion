"""Discover the local resources used by Link Evolution."""

from collections import deque
import os
from pathlib import Path
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISDIR
from time import monotonic

from game_data import ARCHIVE_NAME, INSTALL_DIRECTORY, find_game_directory


CATALOG_FILES = (ARCHIVE_NAME + ".dat", ARCHIVE_NAME + ".toc")
SKIP_DIRECTORIES = {
    "$recycle.bin", "system volume information", "windows", "windowsapps",
    "programdata", "appdata", "node_modules", ".git", ".venv", "__pycache__",
}


def env_directory(name):
    value = os.environ.get(name)
    return Path(value) if value else None


def is_local_path(path):
    return path.is_absolute() and not path.drive.startswith("\\\\")


def scan_directories(roots, depth, maximum, *, deadline=None):
    """Visit directories breadth first without following Windows junctions or symlinks."""
    def has_time():
        return deadline is None or monotonic() < deadline

    unique_roots = dict.fromkeys(root for root in roots if root is not None and is_local_path(root))
    pending = deque((root, 0) for root in unique_roots)
    seen = set(unique_roots)
    while pending and has_time():
        directory, level = pending.popleft()
        try:
            attributes = directory.lstat()
            if (getattr(attributes, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT
                    or not S_ISDIR(attributes.st_mode)):
                continue
            yield directory
            if level >= depth or len(seen) >= maximum:
                continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    if len(seen) >= maximum or not has_time():
                        break
                    if entry.name.casefold() in SKIP_DIRECTORIES or entry.name.startswith("."):
                        continue
                    try:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                        if getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                    except OSError:
                        continue
                    path = Path(entry.path)
                    if path not in seen:
                        seen.add(path)
                        pending.append((path, level + 1))
        except OSError:
            continue


def archive_directory(directory):
    if directory is None or not is_local_path(directory):
        return None
    try:
        if all((directory / name).is_file() for name in CATALOG_FILES):
            canonical = directory.resolve(strict=True)
            if is_local_path(canonical):
                return canonical
    except (OSError, RuntimeError):
        pass
    return None


def registered_installations():
    if os.name != "nt":
        return
    import winreg

    app_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\YuGiOh.exe"
    uninstall = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            flags = winreg.KEY_READ | view
            try:
                with winreg.OpenKey(hive, app_path, access=flags) as key:
                    value, _ = winreg.QueryValueEx(key, "")
                    if isinstance(value, str) and value:
                        yield Path(os.path.expandvars(value.strip('"'))).parent
            except OSError:
                pass
            try:
                with winreg.OpenKey(hive, uninstall, access=flags) as entries:
                    for index in range(winreg.QueryInfoKey(entries)[0]):
                        try:
                            with winreg.OpenKey(entries, winreg.EnumKey(entries, index)) as key:
                                display, _ = winreg.QueryValueEx(key, "DisplayName")
                                if "link evolution" not in str(display).casefold():
                                    continue
                                for field in ("InstallLocation", "DisplayIcon"):
                                    try:
                                        value, _ = winreg.QueryValueEx(key, field)
                                    except OSError:
                                        continue
                                    if isinstance(value, str) and value:
                                        if field == "DisplayIcon":
                                            target, separator, index = value.rpartition(",")
                                            if separator and index.strip().lstrip("+-").isdigit():
                                                value = target
                                        path = Path(os.path.expandvars(value.strip().strip('"')))
                                        yield path.parent if field == "DisplayIcon" else path
                        except OSError:
                            continue
            except OSError:
                pass


def fixed_drives():
    if os.name != "nt":
        return ()
    from ctypes import windll

    drives = windll.kernel32.GetLogicalDrives()
    roots = (f"{letter}:\\" for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ") if drives & (1 << index))
    # Drive types 2 and 3 cover removable and fixed local storage.
    return tuple(Path(root) for root in roots if windll.kernel32.GetDriveTypeW(root) in (2, 3))


def common_roots(drives):
    paths = [root / name for root in drives for name in ("Games", "Jogos", "SteamLibrary")]
    paths.extend(env_directory(name) for name in ("ProgramFiles", "ProgramFiles(x86)"))
    profile = env_directory("USERPROFILE")
    if profile:
        paths.extend(profile / name for name in ("Downloads", "Desktop", "Documents"))
    local = env_directory("LOCALAPPDATA")
    if local:
        paths.extend(local / name for name in ("Programs", "Games", "Jogos"))
    return tuple(dict.fromkeys(path for path in paths if path is not None))


def scan_local_roots(roots, depth, maximum, seconds):
    """Share the scan budget so a large tree does not fill the search queue for other roots."""
    if not roots:
        return
    end = monotonic() + seconds
    per_root = max(1, maximum // len(roots))
    for index, root in enumerate(roots):
        now = monotonic()
        if now >= end:
            return
        deadline = now + (end - now) / (len(roots) - index)
        yield from scan_directories((root,), depth, per_root, deadline=deadline)


def catalog_candidates(save=None, known=None, *, scan=False):
    """Yield distinct candidate folders. The caller verifies the actual catalog format."""
    def candidates():
        yield known
        if save is not None:
            yield from save.parents[:8]
        yield find_game_directory()
        yield from registered_installations()

        system = os.environ.get("SystemDrive", "C:").casefold()
        drives = tuple(sorted(fixed_drives(), key=lambda drive: drive.drive.casefold() == system))
        roots = common_roots(drives)
        for root in roots:
            yield root
            yield root / INSTALL_DIRECTORY
        if scan:
            yield from scan_local_roots(roots, 6, 1500, 0.5)
            yield from scan_local_roots(drives, 5, 3000, 1.0)

    seen = set()
    checked = set()
    for candidate in candidates():
        if candidate is None or candidate in checked:
            continue
        checked.add(candidate)
        folder = archive_directory(candidate)
        if folder is not None and folder not in seen:
            seen.add(folder)
            yield folder
