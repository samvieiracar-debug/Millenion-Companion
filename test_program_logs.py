from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from program_logs import PROGRAM_LOGGER_NAME, ProgramLogs, log_event


class ProgramLogsTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "program-logs.sqlite3"

    def test_combined_search_filters_and_both_cursor_directions(self):
        logs = ProgramLogs(self.path)
        since = datetime.now(timezone.utc) - timedelta(seconds=2)
        selected = [
            logs.record("warning", "boosters", "opening.waiting", "Sincronização pendente.", {"code": "awaiting_save"})
            for _ in range(4)
        ]
        logs.record("error", "boosters", "opening.failed", "Sincronização pendente.")
        latest = logs.record("warning", "save", "save.waiting", "Sincronização pendente.")
        until = (datetime.now(timezone.utc) + timedelta(seconds=2)).isoformat()
        filters = dict(level="warning", category="boosters", q="sincronizacao", since=since, until=until, limit=2)
        page = logs.page(**filters)
        self.assertEqual([row["id"] for row in page["items"]], selected[2:][::-1])
        self.assertEqual(page["latest_id"], latest)
        self.assertEqual(page["categories"], ["boosters", "save"])
        older = logs.page(**filters, before=page["next_before"])
        self.assertEqual([row["id"] for row in older["items"]], selected[:2][::-1])
        self.assertIsNone(older["next_before"])
        newer = logs.page(**filters, after=0)
        self.assertEqual([row["id"] for row in newer["items"]], selected[:2][::-1])
        self.assertTrue(newer["has_more"])
        self.assertEqual([row["id"] for row in logs.page(**filters, after=newer["next_after"])["items"]],
                         selected[2:][::-1])
        self.assertEqual(logs.page(q="awaiting_save")["items"][0]["details"], {"code": "awaiting_save"})
        self.assertFalse(logs.page(q="%")["items"])
        self.assertEqual(logs.latest_id(), latest)

    def test_retention_and_counter_persist_when_reopened(self):
        logs = ProgramLogs(self.path, max_entries=3, retention_days=2)
        ids = [logs.record("info", "app", "app.test", "Registro.") for _ in range(5)]
        self.assertEqual([row["id"] for row in logs.page()["items"]], ids[-3:][::-1])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE program_logs SET timestamp = '1990-01-01T12:00:00.000Z' WHERE id = ?", (ids[-1],))
        restarted = ProgramLogs(self.path, max_entries=3, retention_days=2)
        self.assertEqual([row["id"] for row in restarted.page()["items"]], ids[-3:-1][::-1])
        latest = restarted.record("info", "app", "app.test", "Novo registro.")
        self.assertGreater(latest, ids[-1])

    def test_structured_metadata_and_python_logging_exclude_private_data(self):
        logs = ProgramLogs(self.path)
        logger = logging.getLogger(PROGRAM_LOGGER_NAME)
        original_level, original_propagate = logger.level, logger.propagate
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        logger.addHandler(logs.handler)
        self.addCleanup(logger.removeHandler, logs.handler)
        self.addCleanup(logger.setLevel, original_level)
        self.addCleanup(setattr, logger, "propagate", original_propagate)
        log_event("debug", "http", "http.request", "Requisição concluída.", method="GET", route="/api/decks/{deck_id}",
                  status=404, duration_ms=7.123, client="local", body={"save": "secret-raw-data"}, token="unwanted",
                  path=r"D:\Dados\savegame.dat")
        logs.record("warning", "save", "save.rejected", r"Falha em D:\Usuário\savegame.dat",
                    {"reason": "Conta não autorizada", "backup": "arquivo", "profile_changed": False})
        logs.handler.handle(logging.LogRecord(
            "uvicorn.error", logging.ERROR, "", 1, "Credential %s", ("raw-secret-token",),
            (ValueError, ValueError("Request body raw-secret-token"), None),
        ))
        python, save, request = logs.page()["items"]
        self.assertEqual(python["details"], {"error_type": "ValueError", "logger": "uvicorn"})
        self.assertNotIn("Credential", python["message"])
        self.assertEqual(save["details"], {"profile_changed": False})
        self.assertNotIn("savegame.dat", save["message"])
        self.assertEqual(request["details"], {"client": "local", "duration_ms": 7.12, "method": "GET",
                                              "route": "/api/decks/{deck_id}", "status": 404})
        for private in ("raw-secret-token", "secret-raw-data", "unwanted", "D:\\Usuário"):
            self.assertFalse(logs.page(q=private)["items"])

    def test_concurrent_writers_keep_unique_entries(self):
        logs = ProgramLogs(self.path)
        with ThreadPoolExecutor(max_workers=4) as pool:
            ids = list(pool.map(lambda index: logs.record("info", "app", "app.test", "Registro.",
                                                          {"count": index}), range(40)))
        self.assertNotIn(None, ids)
        items = logs.page(limit=50)["items"]
        self.assertEqual([row["id"] for row in items], sorted(set(ids), reverse=True))
        self.assertEqual({row["details"]["count"] for row in items}, set(range(40)))
