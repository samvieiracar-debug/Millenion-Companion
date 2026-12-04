"""Local, bounded diagnostics for the Companion process."""

from collections.abc import Mapping
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import logging
import math
from pathlib import Path
import re
import sqlite3
import unicodedata


PROGRAM_LOGGER_NAME = "millennium_companion.program"
LEVELS = ("debug", "info", "warning", "error", "critical")
_LOGGER = logging.getLogger(PROGRAM_LOGGER_NAME)
_LEVEL_NUMBERS = dict(zip(LEVELS, (logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL)))
_IDENTIFIER = re.compile(r"[a-z][a-z0-9_]*(?:[.-][a-z0-9_]+)*\Z", re.ASCII)
_CODE = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}\Z", re.ASCII)
_DUEL_SESSION = re.compile(r"[a-f0-9]{32}\Z", re.ASCII)
_ROUTE = re.compile(r"/(?:[a-zA-Z][a-zA-Z0-9_-]*|\{[a-zA-Z_]\w*(?::[a-zA-Z_]\w*)?\})"
                    r"(?:/(?:[a-zA-Z][a-zA-Z0-9_-]*|\{[a-zA-Z_]\w*(?::[a-zA-Z_]\w*)?\}))*"
                    r"/?\Z", re.ASCII)
_PRIVATE_TEXT = re.compile(
    r"https?://|[a-z]:[\\/]|\\\\|\b(?:bearer|basic)\s+\S+|"
    r"\b(?:authorization|cookie|senha|password|secret|token|body|payload)\s*[:=]|"
    r"[{\[]\s*[\"{\[]|\b[A-Za-z0-9+/=_-]{44,}\b",
    re.IGNORECASE,
)
_METHODS = frozenset(("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "WS"))
_NUMBER_DETAILS = frozenset(("candidate_count", "card_count", "count", "deck_id", "dp_cost", "event_count", "pack_count",
                             "pack_id", "pack_types", "queue_depth", "record_id", "series", "slot", "turn"))
_FLAG_DETAILS = frozenset(("backup", "backup_created", "changed", "game_open", "persisted", "profile_changed",
                           "queued", "remote", "replace", "result", "same_slot"))
_CODE_DETAILS = frozenset(("action", "catalog_status", "client", "code", "error_type", "field", "kind", "location", "mode",
                           "operation", "outcome", "reason", "result", "source", "starter_status", "state", "status",
                           "transport"))
_APP_LOGGERS = frozenset(("__main__", "backend", "booster_fifo", "booster_opening", "campaign_art", "card_images",
                          "companion_routes", "decks", "duel_tracker", "game_data", "game_duel", "game_installation",
                          "game_session", "local_access", "pack_routes", "save_reader", "save_slots", "save_source"))
_THIRD_PARTY_LOGGERS = frozenset(("asyncio", "fastapi", "httpcore", "httpx", "PIL", "starlette", "uvicorn", "websockets"))


def _level(value):
    if type(value) is int:
        return next((name for name in reversed(LEVELS) if value >= _LEVEL_NUMBERS[name]), "debug")
    name = value.lower() if isinstance(value, str) else ""
    return name if name in _LEVEL_NUMBERS else None


def log_event(level, category, event, message, **details):
    """Emit a diagnostic using fixed messages and typed metadata supplied by the caller."""
    name = _level(level)
    if name is not None:
        _LOGGER.log(_LEVEL_NUMBERS[name], message, extra={"program_category": category, "program_event": event,
                                                         "program_details": details})


def _safe_details(details):
    if not isinstance(details, Mapping):
        return {}
    clean = {}
    for key, value in details.items():
        if key in _NUMBER_DETAILS and type(value) is int and 0 <= value <= 2**31 - 1:
            clean[key] = value
        elif key in _FLAG_DETAILS and type(value) is bool:
            clean[key] = value
        elif key in _CODE_DETAILS and isinstance(value, str) and _CODE.fullmatch(value):
            clean[key] = value
        elif key == "duel_session" and isinstance(value, str) and _DUEL_SESSION.fullmatch(value):
            clean[key] = value
        elif key == "method" and isinstance(value, str) and value in _METHODS:
            clean[key] = value
        elif key == "route" and isinstance(value, str) and len(value) <= 180 and (value == "/" or _ROUTE.fullmatch(value)):
            clean[key] = value
        elif key == "status" and type(value) is int and 100 <= value <= 599:
            clean[key] = value
        elif key == "duration_ms" and type(value) in (int, float) and 0 <= value <= 86_400_000 and math.isfinite(value):
            clean[key] = round(value, 2)
        elif key == "logger" and isinstance(value, str) and (
                value in _APP_LOGGERS or value in _THIRD_PARTY_LOGGERS or value in ("python", "third-party")):
            clean[key] = value
    return clean


def _label(value, fallback):
    if isinstance(value, str) and len(value) <= 64:
        value = value.strip().lower()
        if _IDENTIFIER.fullmatch(value):
            return value
    return fallback


def _message(value):
    if not isinstance(value, str) or not value.strip() or _PRIVATE_TEXT.search(value):
        return "Evento registrado pelo Companion."
    return " ".join(value.split())[:300]


def _search_key(value):
    return "".join(char for char in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(char))


def _stamp(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if not isinstance(value, datetime):
        raise ValueError("Use data e horário no formato ISO 8601.")
    value = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class _ProgramLogHandler(logging.Handler):
    def __init__(self, logs):
        super().__init__(level=logging.DEBUG)
        self.logs = logs

    def emit(self, record):
        if record.name == PROGRAM_LOGGER_NAME and hasattr(record, "program_event"):
            self.logs.record(record.levelno, getattr(record, "program_category", None), record.program_event,
                             record.msg, getattr(record, "program_details", None))
            return
        source = record.name.partition(".")[0]
        if source not in _APP_LOGGERS and record.levelno < logging.WARNING:
            return
        if source not in _APP_LOGGERS | _THIRD_PARTY_LOGGERS:
            source = "third-party"
        details = {"logger": source}
        if record.exc_info and record.exc_info[0] is not None:
            details["error_type"] = record.exc_info[0].__name__
        messages = {
            "debug": "Diagnóstico interno do Python.",
            "info": "Evento interno do Python.",
            "warning": "Aviso interno do Python.",
            "error": "Falha interna do Python.",
            "critical": "Falha crítica do Python.",
        }
        level = _level(record.levelno)
        self.logs.record(level, "python", "python." + level, messages[level], details)


class ProgramLogs:
    def __init__(self, db_path, *, max_entries=20_000, retention_days=14):
        if max_entries < 1 or retention_days <= 0:
            raise ValueError("O período de retenção e o limite de registros devem ser positivos.")
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_entries = max_entries
        self.retention = timedelta(days=retention_days)
        self.handler = _ProgramLogHandler(self)
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS program_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    category TEXT NOT NULL,
                    event TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT NOT NULL,
                    search_text TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS program_logs_timestamp ON program_logs(timestamp);
                CREATE INDEX IF NOT EXISTS program_logs_category ON program_logs(category, id);
                CREATE INDEX IF NOT EXISTS program_logs_duel_session
                    ON program_logs(json_extract(details, '$.duel_session'), id)
                    WHERE category = 'duel';
            """)
            self._prune(db, datetime.now(timezone.utc))

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=0.75)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA synchronous = NORMAL")
        return db

    def _prune(self, db, current, row_id=None):
        db.execute("DELETE FROM program_logs WHERE timestamp < ?", (_stamp(current - self.retention),))
        if row_id is None:
            row_id = db.execute("SELECT COALESCE(MAX(id), 0) FROM program_logs").fetchone()[0]
        if row_id > self.max_entries:
            db.execute("DELETE FROM program_logs WHERE id <= ?", (row_id - self.max_entries,))

    def record(self, level, category, event, message, details=None):
        name = _level(level)
        if name is None:
            return None
        category, event = _label(category, "program"), _label(event, "program.event")
        message = _message(message)
        details = json.dumps(_safe_details(details), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        search_text = _search_key(" ".join((name, category, event, message, details)))
        current = datetime.now(timezone.utc)
        try:
            with closing(self._connect()) as db, db:
                cursor = db.execute("""
                    INSERT INTO program_logs(timestamp, level, category, event, message, details, search_text)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (_stamp(current), name, category, event, message, details, search_text))
                self._prune(db, current, cursor.lastrowid)
                return cursor.lastrowid
        except (OSError, sqlite3.Error):
            # Diagnostics are best effort, including when another process holds a write lock.
            return None

    def latest_id(self):
        with closing(self._connect()) as db:
            return db.execute("SELECT COALESCE(MAX(id), 0) FROM program_logs").fetchone()[0]

    def duel_events(self, duel_id):
        if not _DUEL_SESSION.fullmatch(duel_id):
            return []
        with closing(self._connect()) as db:
            rows = db.execute("""
                SELECT id, timestamp, level, category, event, message, details
                FROM program_logs WHERE category = 'duel' AND json_extract(details, '$.duel_session') = ?
                AND timestamp >= ? ORDER BY id DESC LIMIT 200
            """, (duel_id, _stamp(datetime.now(timezone.utc) - self.retention))).fetchall()
        return [{**row, "details": json.loads(row["details"])} for row in reversed(rows)]

    def page(self, *, level=None, category=None, q=None, since=None, until=None, before=None, after=None, limit=60):
        if not 1 <= limit <= 200:
            raise ValueError("Escolha um limite de 1 a 200 registros.")
        since = _stamp(since) if since is not None else None
        until = _stamp(until) if until is not None else None
        if since and until and since > until:
            raise ValueError("A data de início precisa ser anterior à data de fim.")
        filters = [
            ("timestamp >= ?", _stamp(datetime.now(timezone.utc) - self.retention)),
            ("level = ?", level.lower() if level else None),
            ("category = ?", category.lower() if category else None),
            ("instr(search_text, ?) > 0", _search_key(q.strip()) if q and q.strip() else None),
            ("timestamp >= ?", since),
            ("timestamp <= ?", until),
            ("id < ?", before),
            ("id > ?", after),
        ]
        clauses, values = zip(*((fragment, value) for fragment, value in filters if value is not None))
        if level is None:
            clauses += ("NOT (category = 'http' AND event = 'request' AND level = 'debug')",)
        order = "ASC" if after is not None else "DESC"
        query = ("SELECT id, timestamp, level, category, event, message, details FROM program_logs WHERE "
                 + " AND ".join(clauses) + f" ORDER BY id {order} LIMIT ?")
        with closing(self._connect()) as db:
            db.execute("BEGIN")
            rows = db.execute(query, (*values, limit + 1)).fetchall()
            categories = [row[0] for row in db.execute(
                "SELECT DISTINCT category FROM program_logs WHERE timestamp >= ? ORDER BY category", (values[0],))]
            latest = db.execute("SELECT COALESCE(MAX(id), 0) FROM program_logs").fetchone()[0]
        items = [{**row, "details": json.loads(row["details"])} for row in rows[:limit]]
        has_more = len(rows) > limit
        if after is not None:
            items.reverse()
        return {"items": items, "next_before": items[-1]["id"] if has_more and after is None else None,
                "next_after": items[0]["id"] if items else after, "has_more": has_more, "latest_id": latest,
                "levels": list(LEVELS), "categories": categories}
