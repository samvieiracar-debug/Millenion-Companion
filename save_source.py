"""Windows discovery and local preferences for the save watched by Companion."""

from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from time import monotonic
from typing import Literal

from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from game_data import Catalog
from game_installation import CATALOG_FILES, catalog_candidates, env_directory, scan_directories
from game_session import active_steam_save
from program_logs import log_event
from save_reader import APP_ID, SIZE, discover_saves, parse_save, read_stable


SAVE_NAME = "savegame.dat"


def find_installation(save=None, known=None, *, scan=False):
    return next(catalog_candidates(save, known, scan=scan), None)


def save_path(value):
    path = Path(value)
    if not path.is_absolute() or path.drive.startswith("\\\\"):
        raise ValueError("Escolha um caminho completo em uma unidade local.")
    if path.is_dir():
        path /= SAVE_NAME
    path = path.resolve(strict=True)
    if not path.is_file() or path.stat().st_size != SIZE:
        raise ValueError("Escolha um save do Yu-Gi-Oh! Link Evolution.")
    raw, _, _ = read_stable(path)
    parse_save(raw)
    return path


def save_candidates(game_directory, known):
    yield from sorted(discover_saves(), key=lambda path: not active_steam_save(path))
    if game_directory is not None:
        yield from (directory / SAVE_NAME for directory in scan_directories((game_directory,), 4, 1200))
    data_roots = [env_directory(key) for key in ("APPDATA", "LOCALAPPDATA", "PUBLIC")]
    for root in data_roots:
        if root is None:
            continue
        for parent in (root, root / "Documents"):
            try:
                yield from parent.glob(f"*/{APP_ID}/remote/{SAVE_NAME}")
                yield from parent.glob(f"*/*/{APP_ID}/remote/{SAVE_NAME}")
            except OSError:
                continue
    if known is not None:
        yield known


def discover_save(game_directory=None, known=None):
    seen = set()
    for candidate in save_candidates(game_directory, known):
        if candidate in seen:
            continue
        seen.add(candidate)
        try:
            return save_path(candidate)
        except (OSError, ValueError):
            continue
    return None


@dataclass(frozen=True)
class Source:
    mode: Literal["manual", "auto"] = "auto"
    path: Path | None = None
    game_directory: Path | None = None
    manual_game_directory: bool = False


def resolve_startup_source(source):
    # A temporarily unavailable file must not move the user to another profile.
    if source.mode == "auto" and source.path is None:
        return replace(source, path=discover_save(source.game_directory))
    return source


def catalog_quality(catalog):
    if not getattr(catalog, "packs", ()):
        return 0
    return 2 if getattr(catalog, "starter_status", None) == "complete" else 1


def locate_catalog(save, game, *, scan=False, current=None, stopped=None):
    best = current if current is not None else Catalog()
    quality = catalog_quality(best)
    if quality == 2:
        return best
    for candidate in catalog_candidates(save, game, scan=scan):
        if stopped is not None and stopped.is_set():
            break
        if quality and current is not None and candidate == getattr(current, "source_directory", None):
            continue
        start = monotonic()
        loaded = Catalog.load(candidate)
        log_event("debug", "catalog", "candidate_checked", "Arquivos de uma instalação foram conferidos.",
                  catalog_status=loaded.status, starter_status=loaded.starter_status,
                  pack_count=len(loaded.packs), duration_ms=round((monotonic() - start) * 1000))
        candidate_quality = catalog_quality(loaded)
        if candidate_quality > quality or (
                not quality and getattr(best, "source_directory", None) is None):
            best, quality = loaded, candidate_quality
        if quality == 2:
            break
    return best


def load_startup_catalog(source):
    initial_game = source.game_directory
    hint = source.path
    if hint is None and source.mode == "auto":
        hint = discover_save()
    catalog = locate_catalog(hint, initial_game, scan=True)
    if catalog.game_dir is not None:
        game = catalog.game_dir
        source = replace(source, game_directory=game,
                         manual_game_directory=source.manual_game_directory and game == initial_game)
        return resolve_startup_source(source), catalog
    if catalog.source_directory is None and initial_game is not None:
        catalog.source_directory = initial_game
        catalog.status = "unavailable"
    fallback = initial_game or catalog.source_directory
    if source.path is None and source.mode == "auto":
        return replace(source, path=discover_save(fallback) if fallback is not None else hint), catalog
    return source, catalog


class SourcePreferences:
    def __init__(self, database):
        self.file = database.with_name(f"{database.stem}-save-source.json")

    def load(self):
        try:
            values = json.loads(self.file.read_text(encoding="utf-8"))
            mode = values["mode"]
            path = Path(values["path"]) if values.get("path") else None
            game = Path(values["game_directory"]) if values.get("game_directory") else None
            if mode in ("manual", "auto") and (mode != "manual" or path is not None):
                return Source(mode, path, game, game is not None and values.get("manual_game_directory") is True)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass
        return None

    def save(self, source):
        temporary = None
        try:
            with NamedTemporaryFile(dir=self.file.parent, prefix=".save-source-", delete=False,
                                    mode="w", encoding="utf-8") as output:
                temporary = Path(output.name)
                json.dump({"mode": source.mode, "path": str(source.path) if source.path else None,
                           "game_directory": str(source.game_directory) if source.game_directory else None,
                           "manual_game_directory": source.manual_game_directory},
                          output, ensure_ascii=False)
                output.flush()
                os.fsync(output.fileno())
            temporary.replace(self.file)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


class SaveSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["manual", "auto"]
    path: str | None = Field(None, min_length=1, max_length=4096)


class GameDirectorySelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=4096)


def validate_game_directory(value):
    folder = Path(value)
    if not folder.is_absolute() or folder.drive.startswith("\\\\"):
        raise ValueError("Escolha uma pasta em uma unidade local.")
    folder = folder.resolve(strict=True)
    if not folder.is_dir() or folder.drive.startswith("\\\\"):
        raise ValueError("Escolha a pasta de instalação do jogo.")
    missing = [name for name in CATALOG_FILES if not (folder / name).is_file()]
    if missing:
        raise ValueError("Arquivos do jogo ausentes nesta pasta: " + ", ".join(missing) + ".")
    if not Catalog.load(folder).packs:
        raise ValueError("Os arquivos desta pasta não contêm um catálogo de boosters compatível com o Link Evolution.")
    return folder


def register_save_source(app, monitor, catalog, access, initial=None):
    preferences = SourcePreferences(monitor.store.path)
    selected = initial or preferences.load() or Source(game_directory=getattr(catalog, "game_dir", None))
    change_lock = Lock()
    discovery = "not_found" if initial is not None and not catalog_quality(catalog) else "idle"
    scan_pending = False
    watch_first_save = monitor.auto_discover

    def set_discovery(value, **details):
        nonlocal discovery
        if value != discovery:
            discovery = value
            monitor.revision += 1
            messages = {
                "searching": "Busca de arquivos do jogo iniciada.",
                "not_found": "Busca de catálogo encerrada sem uma pasta pronta para carregar.",
                "reload_required": "Catálogo encontrado. Recarregamento necessário.",
                "idle": "Busca de catálogo encerrada.",
            }
            log_event("warning" if value == "not_found" else "info", "catalog", "discovery_changed",
                      messages[value], state=value, **details)

    def schedule_scan():
        nonlocal scan_pending
        scan_pending = True
        with monitor.lock:
            set_discovery("searching")

    def scan_catalog():
        nonlocal scan_pending, selected, watch_first_save
        with change_lock, monitor.lock:
            found_save = watch_first_save and not monitor.auto_discover and monitor.status == "connected"
            if found_save:
                watch_first_save = False
            if not scan_pending and not (found_save and catalog_quality(catalog) < 2 and discovery != "reload_required"):
                return
            scan_pending = False
            path = None if monitor.auto_discover else monitor.save
            before = selected
            set_discovery("searching")

        start = monotonic()
        loaded = locate_catalog(path, before.game_directory, scan=True, current=catalog, stopped=monitor.stop)
        duration = round((monotonic() - start) * 1000)
        with change_lock, monitor.lock:
            if monitor.stop.is_set():
                return
            if before is not selected:
                return
            if path is None and not monitor.auto_discover:
                path = monitor.save
            if catalog_quality(loaded) <= catalog_quality(catalog):
                set_discovery("idle" if catalog_quality(catalog) == 2 else "not_found",
                              duration_ms=duration, pack_count=len(loaded.packs))
                return
            source = replace(selected, path=path, game_directory=loaded.game_dir,
                             manual_game_directory=selected.manual_game_directory
                             and loaded.game_dir == selected.game_directory)
            try:
                preferences.save(source)
            except OSError:
                set_discovery("not_found", code="preferences_write_failed", duration_ms=duration)
            else:
                selected = source
                set_discovery("reload_required", duration_ms=duration, pack_count=len(loaded.packs))

    app.state.catalog_discovery = lambda: discovery
    app.state.scan_game_catalog = scan_catalog

    def ensure_local(request):
        if not getattr(request.state, "is_local", False) or not access.same_origin(request):
            raise HTTPException(403, "Altere estas pastas no computador do Companion.")

    def status(*, reload=False):
        with monitor.lock:
            path = None if monitor.auto_discover else monitor.save
            game_directory = selected.game_directory or getattr(catalog, "game_dir", None)
            active_directory = getattr(catalog, "source_directory", None) or getattr(catalog, "game_dir", None)
            packs = getattr(catalog, "packs", ())
            return {
                "mode": selected.mode, "path": str(path) if path else None,
                "directory": str(path.parent) if path else None,
                "game_directory": str(game_directory) if game_directory else None,
                "catalog_status": getattr(catalog, "status", "missing"),
                "catalog_discovery": discovery,
                "pack_count": len(packs),
                "save_error": monitor.message if monitor.status != "connected" and monitor.checked_at else None,
                "restart_required": reload or discovery == "reload_required" or (
                    discovery not in ("searching", "not_found") and bool(game_directory and game_directory != active_directory)
                ),
            }

    @app.get("/api/settings/save-source")
    def get_source(request: Request):
        ensure_local(request)
        return status()

    @app.post("/api/settings/game-directory/scan")
    def scan_game_directory(request: Request):
        ensure_local(request)
        with change_lock:
            if discovery != "reload_required":
                schedule_scan()
            return status()

    @app.put("/api/settings/game-directory")
    def set_game_directory(body: GameDirectorySelection, request: Request):
        nonlocal selected, scan_pending
        ensure_local(request)
        with change_lock:
            try:
                game = validate_game_directory(body.path)
            except (OSError, ValueError) as error:
                log_event("warning", "catalog", "manual_directory_rejected",
                          "A pasta de jogo selecionada não pôde ser validada.")
                message = str(error) if isinstance(error, ValueError) else "Não foi possível abrir a pasta do jogo."
                raise HTTPException(422, message) from error
            with monitor.lock:
                path = None if monitor.auto_discover else monitor.save
                source = replace(selected, path=path, game_directory=game, manual_game_directory=True)
                try:
                    preferences.save(source)
                except OSError as error:
                    log_event("error", "catalog", "manual_directory_save_failed",
                              "Falha ao guardar a preferência da pasta do jogo.")
                    raise HTTPException(503, "Não foi possível salvar a pasta do jogo.") from error
                selected = source
                scan_pending = False
                set_discovery("idle")
            log_event("info", "catalog", "manual_directory_selected",
                      "Pasta do jogo aceita após validação.")
            return status(reload=True)

    @app.put("/api/settings/save-source")
    def set_source(body: SaveSelection, request: Request):
        nonlocal selected
        ensure_local(request)
        with change_lock:
            known = selected.game_directory or getattr(catalog, "game_dir", None)
            try:
                if body.mode == "manual":
                    if body.path is None:
                        raise ValueError("Escolha o arquivo do save ou a pasta que o contém.")
                    path = save_path(body.path)
                    game = known if selected.manual_game_directory else find_installation(path, known)
                else:
                    if body.path is not None:
                        raise ValueError("Use a escolha manual para informar um caminho.")
                    game = known if selected.manual_game_directory else find_installation(known=known, scan=True)
                    path = discover_save(game, selected.path if selected.mode == "manual" else None)
                    if path is None:
                        log_event("warning", "save", "source_not_found",
                                  "A busca automática não encontrou um save válido.", mode=body.mode)
                        raise HTTPException(404, "Nenhum save foi encontrado. Selecione o arquivo pelo Explorador.")
                    if not selected.manual_game_directory:
                        game = find_installation(path, game)
            except (OSError, ValueError) as error:
                log_event("warning", "save", "source_rejected", "O save selecionado não pôde ser validado.",
                          mode=body.mode)
                message = str(error) if isinstance(error, ValueError) else "O save não pôde ser aberto nesse caminho."
                raise HTTPException(422, message) from error
            source = replace(selected, mode=body.mode, path=path, game_directory=game)

            def persist():
                nonlocal selected
                preferences.save(source)
                selected = source

            try:
                changed = monitor.auto_discover or monitor.save != path
                monitor.select_save(path, persist)
            except OSError as error:
                log_event("error", "save", "source_save_failed", "Falha ao guardar a preferência do save.",
                          mode=body.mode)
                raise HTTPException(503, "Não foi possível salvar a preferência do Companion.") from error
            log_event("info", "save", "source_selected", "Seleção de save concluída.",
                      mode=body.mode, changed=changed)
            if catalog_quality(catalog) < 2:
                schedule_scan()
            return status()
