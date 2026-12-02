from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from fastapi.testclient import TestClient

from backend import Monitor, create_app
from program_logs import log_event
from save_reader import now
from test_backend import fixture


ENDPOINT = "/api/program-logs"


def host(app):
    return TestClient(app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 51000),
                      raise_server_exceptions=False)


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.save = self.folder / "savegame.dat"
        self.save.write_bytes(fixture())
        self.database = self.folder / "activity.sqlite3"
        self.monitor = Monitor(self.save, self.database)
        self.app = create_app(self.monitor)

    def test_records_routes_and_errors_without_paths_payloads_or_query_strings(self):
        private = "private-test-pairing-secret"

        @self.app.post("/api/test-operation/{item}")
        def failed(item: str):
            raise RuntimeError(private)

        with host(self.app) as client:
            self.assertEqual(client.post(f"/api/test-operation/{private}", params={"key": private},
                                         json={"private_body": private}).status_code, 500)
            self.assertEqual(client.get("/api/gallery", params={"key": private}).status_code, 200)
            logs = client.get(ENDPOINT, params={"q": "/api/test-operation", "category": "http"}).json()
            self.assertEqual(len(logs["items"]), 1)
            item = logs["items"][0]
            self.assertEqual(item["level"], "error")
            self.assertEqual(item["details"]["route"], "/api/test-operation/{item}")
            self.assertEqual(item["details"]["method"], "POST")
            self.assertEqual(item["details"]["status"], 500)
            self.assertGreaterEqual(item["details"]["duration_ms"], 0)
            self.assertNotIn(private, client.get(ENDPOINT).text)
            self.assertEqual(client.get(ENDPOINT, params={"since": "2026-11-30", "until": "2026-11-29"}).status_code, 422)
            self.assertEqual(client.get(ENDPOINT).json()["latest_id"], logs["latest_id"])

    def test_browser_events_persist_across_sessions_and_stay_outside_the_game_history(self):
        with host(self.app) as client:
            self.assertEqual(client.post(ENDPOINT + "/client", json={
                "event": "window_applied", "source": "settings", "mode": "borderless"
            }).status_code, 204)
            self.assertEqual(client.post(ENDPOINT + "/client", json={
                "event": "interface_error", "source": "settings", "message": "never collect user text"
            }).status_code, 422)
        with host(create_app(Monitor(self.save, self.database))) as client:
            page = client.get(ENDPOINT, params={"category": "desktop", "level": "info", "limit": 1}).json()
            self.assertEqual(len(page["items"]), 1, page)
            item = page["items"][0]
            self.assertEqual(item["details"]["mode"], "borderless")
            self.assertEqual(item["event"], "window_applied")
            self.assertEqual(client.get(ENDPOINT, params={"after": item["id"], "category": "desktop"}).json()["items"], [])
            self.assertNotIn("never collect user text", client.get(ENDPOINT).text)
        with closing(sqlite3.connect(self.database)) as db:
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='program_logs'").fetchone())
        self.assertTrue((self.folder / "program-logs.sqlite3").is_file())

    def test_paired_device_cannot_read_logs(self):
        with host(self.app) as local:
            access = self.app.state.access
            access.address = "192.168.1.12"
            access.secret = "test-pairing-secret"
            access.server = SimpleNamespace(should_exit=False)
            lan = TestClient(self.app, base_url="http://192.168.1.12:8768", client=("192.168.1.16", 51001))
            self.addCleanup(lan.close)
            self.assertEqual(lan.get(ENDPOINT).status_code, 401)
            self.assertEqual(lan.post("/pair", json={"secret": access.secret}).status_code, 204)
            self.assertEqual(lan.get(ENDPOINT).status_code, 403)
            self.assertEqual(lan.get(f"/api/duel-tracker/journal/{'a' * 32}/logs").status_code, 403)
            self.assertEqual(lan.post(ENDPOINT + "/client", json={"event": "page_opened", "source": "decks"}).status_code, 204)
            page = local.get(ENDPOINT, params={"category": "app", "q": "page_opened"}).json()
            self.assertEqual(page["items"][0]["details"]["client"], "lan")
            self.assertNotIn(access.secret, local.get(ENDPOINT).text)
            self.assertEqual(local.get(ENDPOINT, headers={"Origin": "https://foreign.invalid"}).status_code, 403)

    def test_match_logs_are_scoped_to_journal_profile_and_explicit_session(self):
        match_id, other_id = "a" * 32, "b" * 32
        path = f"/api/duel-tracker/journal/{match_id}/logs"
        stamp = now()
        with host(self.app) as client:
            log_event("info", "duel", "tracker_started", "Duelo detectado.", duel_session=match_id)
            log_event("debug", "duel", "board_changed", "Campo atualizado.", duel_session=match_id)
            log_event("info", "duel", "other_match", "Outro duelo.", duel_session=other_id)
            log_event("info", "app", "no_match", "Sem associação explícita.", duel_session=match_id)
            self.assertEqual(client.get(path).status_code, 404)
            with self.app.state.duel_tracker.connect() as journal:
                journal.execute("""INSERT INTO duels(profile,id,started_at,finished_at,mode,result,payload)
                    VALUES (?,?,?,?,?,?,?)""", ("other-profile", match_id, stamp, stamp, "challenge", "win", "{}"))
            self.assertEqual(client.get(path).status_code, 404)
            with self.app.state.duel_tracker.connect() as journal:
                journal.execute("""INSERT INTO duels(profile,id,started_at,finished_at,mode,result,payload)
                    VALUES (?,?,?,?,?,?,?)""", (self.monitor.store.profile, match_id, stamp, stamp, "challenge", "win", "{}"))
            result = client.get(path)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual([row["event"] for row in result.json()["items"]], ["tracker_started", "board_changed"])
