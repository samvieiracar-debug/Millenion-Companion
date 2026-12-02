import base64
import io
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend import Monitor, create_app


class CampaignArtTests(unittest.TestCase):
    def test_import_restore_and_rejected_replacement_keep_the_last_valid_frame(self):
        source = io.BytesIO()
        Image.new("RGB", (160, 95), "#df7a23").save(source, format="PNG")
        image = base64.b64encode(source.getvalue()).decode("ascii")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app = create_app(Monitor(root / "no-save", root / "test.sqlite"))
            with TestClient(app, base_url="http://127.0.0.1:8870", client=("127.0.0.1", 50000)) as client:
                self.assertEqual(client.get("/api/campaign/art").json(), {"items": []})
                imported = client.put("/api/campaign/art/3", json={"image": image, "episode": "Episódio 1",
                                                                  "tile": {"x": 65, "y": 40}})
                self.assertEqual(imported.status_code, 200)
                metadata = imported.json()
                self.assertEqual(metadata["episode"], "Episódio 1")
                for key, dimensions in {"tile": (640, 480), "hero": (1100, 480)}.items():
                    response = client.get(metadata[key])
                    self.assertEqual(response.headers["content-type"], "image/webp")
                    with Image.open(io.BytesIO(response.content)) as variant:
                        self.assertEqual(variant.size, dimensions)
                self.assertEqual(client.put("/api/campaign/art/3", json={"image": "broken!"}).status_code, 422)
                self.assertEqual(client.get("/api/campaign/art").json()["items"], [metadata])
                self.assertEqual(client.delete("/api/campaign/art/3").status_code, 204)
                self.assertEqual(client.get(metadata["tile"]).status_code, 404)
