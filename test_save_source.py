from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import Monitor, create_app
from game_data import ARCHIVE_NAME, Catalog
from game_installation import catalog_candidates
from save_source import (Source, SourcePreferences, find_installation, load_startup_catalog,
                         resolve_startup_source)
from test_backend import fixture
from test_packs import PACK


SOURCE = "/api/settings/save-source"
GAME_DIRECTORY = "/api/settings/game-directory"
SCAN_CATALOG = GAME_DIRECTORY + "/scan"


class SaveSourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.original = self.root / "original.dat"
        self.original.write_bytes(fixture(dp=750))
        self.database = self.root / "histórico.sqlite"
        self.monitor = Monitor(self.original, self.database)
        self.monitor.tick()
        self.catalog = Catalog()
        self.app = create_app(self.monitor, self.catalog)
        self.client = TestClient(self.app, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 50000))
        self.addCleanup(self.client.close)

    def test_folder_selection_reads_in_place_and_keeps_profiles_separate(self):
        folder = self.root / "Perfil de teste"
        folder.mkdir()
        new_save = folder / "savegame.dat"
        contents = fixture(dp=1234)
        new_save.write_bytes(contents)
        before = self.client.get("/api/state").json()
        with patch("save_source.find_installation", return_value=None):
            result = self.client.put(SOURCE, json={"mode": "manual", "path": str(folder)})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual((result.json()["path"], result.json()["directory"], result.json()["mode"]),
                         (str(new_save), str(folder), "manual"))
        after = self.client.get("/api/state").json()
        self.assertNotEqual(after["profile"], before["profile"])
        self.assertEqual(after["data"]["dp"], 1234)
        self.assertEqual(SourcePreferences(self.database).load().path, new_save)
        self.assertEqual(self.original.read_bytes(), fixture(dp=750))
        self.assertEqual(new_save.read_bytes(), contents)

    def test_invalid_file_does_not_change_the_selected_path(self):
        broken = self.root / "invalido.dat"
        contents = fixture()
        contents[-1] ^= 1
        broken.write_bytes(contents)
        for path in (broken, Path("savegame.dat")):
            response = self.client.put(SOURCE, json={"mode": "manual", "path": str(path)})
            self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.monitor.save, self.original)
        self.assertIsNone(SourcePreferences(self.database).load())

    def test_windows_scan_finds_installation_then_save_in_a_subdirectory(self):
        installation = self.root / "Volume" / "Jogos" / "Link Evolution instalado"
        saves = installation / "dados" / "remote"
        saves.mkdir(parents=True)
        for name in ("YuGiOh.exe", ARCHIVE_NAME + ".dat", ARCHIVE_NAME + ".toc"):
            (installation / name).touch()
        expected = saves / "savegame.dat"
        expected.write_bytes(fixture(dp=4321))
        with (patch("game_installation.fixed_drives", return_value=(self.root / "Volume",)),
              patch("game_installation.find_game_directory", return_value=None),
              patch("game_installation.registered_installations", return_value=()),
              patch("game_installation.common_roots", return_value=(self.root / "Volume" / "Jogos",)),
              patch("save_source.discover_saves", return_value=[]),
              patch("save_source.env_directory", return_value=None)):
            result = self.client.put(SOURCE, json={"mode": "auto"})
        self.assertEqual(result.status_code, 200, result.text)
        state = result.json()
        self.assertEqual((state["mode"], state["path"], state["game_directory"]),
                         ("auto", str(expected), str(installation)))
        self.assertEqual(state["catalog_discovery"], "searching")
        self.assertEqual(self.monitor.data()["dp"], 4321)
        self.assertEqual(SourcePreferences(self.database).load().game_directory, installation)

    def test_empty_scan_keeps_current_source(self):
        with (patch("save_source.find_installation", return_value=None),
              patch("save_source.discover_save", return_value=None)):
            self.assertEqual(self.client.put(SOURCE, json={"mode": "auto"}).status_code, 404)
        self.assertEqual(self.monitor.save, self.original)
        self.assertIsNone(SourcePreferences(self.database).load())

    def test_select_game_directory_keeps_the_connected_save_on_restart(self):
        folder = self.root / "Instalação externa"
        folder.mkdir()
        for suffix in ("dat", "toc"):
            (folder / f"{ARCHIVE_NAME}.{suffix}").touch()
        self.assertEqual(self.client.get(SOURCE).json()["pack_count"], 0)
        original = self.original.read_bytes()
        profile = self.monitor.store.profile
        loaded = Catalog()
        loaded.packs = [PACK.copy()]
        loaded.status = "available"
        loaded.source_directory = loaded.game_dir = folder
        with patch("save_source.Catalog.load", return_value=loaded) as read_catalog:
            response = self.client.put(GAME_DIRECTORY, json={"path": str(folder)})
        self.assertEqual(response.status_code, 200, response.text)
        read_catalog.assert_called_once_with(folder)
        self.assertEqual(response.json()["game_directory"], str(folder))
        self.assertTrue(response.json()["restart_required"])
        self.assertEqual(self.monitor.store.profile, profile)
        self.assertEqual(self.original.read_bytes(), original)
        selected = SourcePreferences(self.database).load()
        self.assertTrue(selected.manual_game_directory)
        with (patch("save_source.discover_save") as discover, patch("save_source.find_installation") as find):
            resumed = resolve_startup_source(selected)
        self.assertEqual((resumed.mode, resumed.path, resumed.game_directory), ("auto", self.original, folder))
        discover.assert_not_called()
        find.assert_not_called()
        reloaded = create_app(self.monitor, loaded, save_source=resumed)
        with TestClient(reloaded, base_url="http://127.0.0.1:8768", client=("127.0.0.1", 50000)) as client:
            state = client.get(SOURCE).json()
            self.assertEqual((state["catalog_status"], state["pack_count"], state["restart_required"]),
                             ("available", 1, False))
            self.assertEqual([pack["id"] for pack in client.get("/api/pack-studio").json()["items"]], [PACK["id"]])
            response = client.put(SOURCE, json={"mode": "manual", "path": str(self.original)})
            self.assertEqual(response.json()["game_directory"], str(folder))

    def test_missing_or_incompatible_catalog_does_not_replace_the_current_source(self):
        folder = self.root / "Dados incompletos"
        folder.mkdir()
        picker = {"path": str(folder)}
        response = self.client.put(GAME_DIRECTORY, json=picker)
        self.assertEqual(response.status_code, 422)
        self.assertIn(f"{ARCHIVE_NAME}.dat, {ARCHIVE_NAME}.toc", response.json()["detail"])
        (folder / f"{ARCHIVE_NAME}.dat").touch()
        (folder / f"{ARCHIVE_NAME}.toc").write_text("incompatível", encoding="utf-8")
        response = self.client.put(GAME_DIRECTORY, json=picker)
        self.assertEqual(response.status_code, 422)
        self.assertIn("catálogo de boosters compatível", response.json()["detail"])
        self.assertEqual(self.monitor.save, self.original)
        self.assertIsNone(SourcePreferences(self.database).load())

    def test_search_near_the_save_accepts_catalog_files_with_a_renamed_launcher(self):
        folder = self.root / "Jogo"
        save = folder / "userdata" / "savegame.dat"
        save.parent.mkdir(parents=True)
        for name in ("Abrir Jogo.exe", f"{ARCHIVE_NAME}.dat", f"{ARCHIVE_NAME}.toc"):
            (folder / name).touch()
        self.assertEqual(find_installation(save), folder)

    def test_catalog_scan_finds_files_on_another_volume_without_the_standard_launcher(self):
        system = self.root / "Sistema"
        volume = self.root / "Volume secundário"
        expected = volume / "Instalações" / "O jogo" / "dados"
        expected.mkdir(parents=True)
        for index in range(18):
            (system / f"diretório {index}" / "outros").mkdir(parents=True)
        incomplete = volume / "Incompleto"
        incomplete.mkdir()
        (incomplete / f"{ARCHIVE_NAME}.dat").touch()
        for name in ("Abrir Jogo.exe", f"{ARCHIVE_NAME}.dat", f"{ARCHIVE_NAME}.toc"):
            (expected / name).touch()
        with (patch("game_installation.fixed_drives", return_value=(system, volume)),
              patch("game_installation.find_game_directory", return_value=None),
              patch("game_installation.registered_installations", return_value=()),
              patch("game_installation.common_roots", return_value=())):
            self.assertEqual(list(catalog_candidates(self.original, scan=True)), [expected])

    def test_startup_uses_complete_catalog_and_preserves_existing_save(self):
        invalid, partial, expected = (self.root / name for name in ("Corrompido", "Parcial", "Completo"))
        catalogs = [Catalog() for _ in range(3)]
        for catalog, directory in zip(catalogs, (invalid, partial, expected)):
            catalog.source_directory = directory
        catalogs[0].status = "unavailable"
        for catalog in catalogs[1:]:
            catalog.game_dir = catalog.source_directory
            catalog.packs = [PACK.copy()]
        catalogs[-1].starter_status = "complete"
        source = Source("auto", self.original, invalid)
        with (patch("save_source.catalog_candidates", return_value=iter((invalid, partial, expected))),
              patch("save_source.Catalog.load", side_effect=catalogs)):
            result, loaded = load_startup_catalog(source)
        self.assertEqual((result.path, result.game_directory), (self.original, expected))
        self.assertIs(loaded, catalogs[-1])

    def test_running_catalog_scan_persists_catalog_for_restart_without_changing_save(self):
        expected = self.root / "Jogo fora da Steam"
        loaded = Catalog()
        loaded.game_dir = loaded.source_directory = expected
        loaded.packs = [PACK.copy()]
        loaded.starter_status = "complete"
        original = self.original.read_bytes()
        profile = self.monitor.store.profile
        started = self.client.post(SCAN_CATALOG)
        self.assertEqual((started.status_code, started.json()["catalog_discovery"]), (200, "searching"))
        with patch("save_source.locate_catalog", return_value=loaded) as locate:
            self.app.state.scan_game_catalog()
        self.assertEqual(locate.call_args.args[0], self.original)
        status = self.client.get(SOURCE).json()
        self.assertEqual((status["catalog_discovery"], status["game_directory"], status["path"]),
                         ("reload_required", str(expected), str(self.original)))
        self.assertEqual(self.client.get("/api/pack-studio").json()["catalog_discovery"], "reload_required")
        state = self.client.get("/api/state").json()
        self.assertEqual((state["catalog_discovery"], state["profile"]), ("reload_required", profile))
        self.assertEqual(SourcePreferences(self.database).load().game_directory, expected)
        self.assertEqual(self.original.read_bytes(), original)

    def test_paired_clients_and_other_origins_cannot_read_or_select_paths(self):
        access = self.app.state.access
        access.address = "192.168.1.12"
        access.secret = "test-save-source-key"
        access.server = object()
        lan = TestClient(self.app, base_url="http://192.168.1.12:8768", client=("192.168.1.16", 50000))
        self.addCleanup(lan.close)
        self.assertEqual(lan.post("/pair", json={"secret": access.secret}).status_code, 204)
        self.assertEqual(lan.get(SOURCE).status_code, 403)
        self.assertEqual(lan.put(SOURCE, json={"mode": "auto"}).status_code, 403)
        self.assertEqual(lan.put(GAME_DIRECTORY, json={"path": str(self.root)}).status_code, 403)
        self.assertEqual(lan.post(SCAN_CATALOG).status_code, 403)
        other = self.client.put(SOURCE, json={"mode": "auto"}, headers={"Origin": "https://example.invalid"})
        self.assertEqual(other.status_code, 403)
        other = self.client.put(GAME_DIRECTORY, json={"path": str(self.root)},
                                headers={"Origin": "https://example.invalid"})
        self.assertEqual(other.status_code, 403)
