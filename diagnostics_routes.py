"""Local diagnostics and sanitized HTTP and interface events."""

from datetime import datetime
import sqlite3
from time import monotonic, perf_counter
from typing import Literal

from fastapi import HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool

from program_logs import log_event


PREFIX = "/api/program-logs"
Level = Literal["debug", "info", "warning", "error", "critical"]
Page = Literal["home", "collection", "packs", "decks", "campaign", "gallery", "stats",
               "history", "logs", "achievements", "devices", "settings"]
REPORTS = {
    "page_opened": ("info", "app", "Tela aberta."),
    "interface_error": ("error", "app", "Falha na interface."),
    "preference_changed": ("info", "app", "Preferência da interface alterada."),
    "window_applied": ("info", "desktop", "Configuração da janela aplicada."),
    "window_failed": ("warning", "desktop", "Não foi possível aplicar a configuração da janela."),
}
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}
REPEATED_POSTS = {
    "/api/catalog/search", "/api/booster-open/cart/quote", "/api/booster-open/cart/queue/quote",
    "/api/duel-tracker/observe-board", "/api/duel-tracker/observe-highlight",
}


class ClientReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["page_opened", "interface_error", "preference_changed", "window_applied", "window_failed"]
    source: Page
    mode: Literal["windowed", "borderless", "fullscreen"] | None = None
    error_type: Literal["Error", "TypeError", "RangeError", "ReferenceError", "SyntaxError",
                        "NetworkError", "UnknownError"] | None = None
    operation: Literal["language", "theme", "intro", "sound", "muted"] | None = None


def register_diagnostics(app, access, logs):
    recent = {}

    @app.middleware("http")
    async def record_request(request: Request, call_next):
        path = request.scope["path"]
        asset = path.startswith(("/assets/", "/static/"))
        if path.startswith(PREFIX) or (path not in ("/", "/pair") and not path.startswith("/api/") and not asset):
            return await call_next(request)

        started = perf_counter()
        error_type = None
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        except Exception as error:
            error_type = type(error).__name__
            raise
        finally:
            route = ("/assets/{version}/{path:path}" if path.startswith("/assets/") else "/static/{path:path}") if asset else (
                getattr(request.scope.get("route"), "path", None) or "/api/{unknown}"
            )
            method = request.method if request.method in METHODS else "OTHER"
            client = "local" if request.state.is_local else "lan"
            repeated = method in ("GET", "HEAD") or route in REPEATED_POSTS
            key = (route, method, client, status)
            current = monotonic()
            should_sample = not repeated or status >= 500 or (
                status >= 400 and current - recent.get(key, float("-inf")) >= 12
            )
            if should_sample and (not asset or status >= 400):
                if repeated and status < 500:
                    recent[key] = current
                level = "error" if status >= 500 else "warning" if status >= 400 else (
                    "debug" if repeated else "info"
                )
                await run_in_threadpool(log_event, level, "http", "request", "Requisição processada.",
                                        method=method, route=route, client=client, status=status,
                                        duration_ms=round((perf_counter() - started) * 1000), error_type=error_type)
                if method == "POST" and route == "/pair":
                    await run_in_threadpool(log_event, level, "devices", "pairing", "Pareamento processado.",
                                            client=client, status=status)

    @app.get(PREFIX)
    def page(request: Request, response: Response, level: Level | None = None,
             category: str | None = Query(None, pattern=r"^[a-z][a-z0-9_]{0,47}$"),
             q: str | None = Query(None, max_length=160), since: datetime | None = None,
             until: datetime | None = None, before: int | None = Query(None, ge=1),
             after: int | None = Query(None, ge=0), limit: int = Query(60, ge=1, le=150)):
        if not request.state.is_local or not access.same_origin(request):
            raise HTTPException(403, "Abra os logs no computador do Companion.")
        if logs is None:
            raise HTTPException(503, "O armazenamento de logs está indisponível.")
        response.headers["Cache-Control"] = "no-store"
        try:
            return logs.page(level=level, category=category, q=q, since=since, until=until,
                             before=before, after=after, limit=limit)
        except ValueError as error:
            raise HTTPException(422, "Confira o período e os filtros dos logs.") from error
        except (OSError, sqlite3.Error) as error:
            raise HTTPException(503, "Não foi possível ler os logs agora.") from error

    @app.post(PREFIX + "/client", status_code=204)
    async def client_report(body: ClientReport, request: Request):
        pair = "local" if request.state.is_local else "lan"
        key = (pair, body.event, body.source, body.operation)
        current = monotonic()
        if current - recent.get(key, float("-inf")) >= 3:
            recent[key] = current
            level, category, message = REPORTS[body.event]
            await run_in_threadpool(log_event, level, category, body.event, message, client=pair,
                                    source=body.source, mode=body.mode, error_type=body.error_type,
                                    operation=body.operation)
        return Response(status_code=204)
