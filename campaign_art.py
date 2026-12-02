"""Import local campaign frames without changing game data."""

from base64 import b64decode
from binascii import Error as Base64Error
from hashlib import sha256
from io import BytesIO
from typing import Literal

from fastapi import HTTPException, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field

LIMIT_BYTES = 8 * 1024 * 1024
LIMIT_PIXELS = 20_000_000
VARIANTS = {"tile": (640, 480), "hero": (1100, 480)}


class Center(BaseModel):
    x: int = Field(default=50, ge=0, le=100)
    y: int = Field(default=45, ge=0, le=100)

    def ratio(self):
        return self.x / 100, self.y / 100


class ArtImport(BaseModel):
    image: str = Field(max_length=4 * ((LIMIT_BYTES + 2) // 3))
    episode: str = Field(default="", max_length=100)
    time: str = Field(default="", max_length=32)
    source: str = Field(default="", max_length=240)
    tile: Center = Field(default_factory=Center)
    hero: Center = Field(default_factory=Center)


def render_variants(data):
    try:
        decoded = b64decode(data.image, validate=True)
        if len(decoded) > LIMIT_BYTES:
            raise ValueError("Imagem acima de 8 MB.")
        with Image.open(BytesIO(decoded)) as original:
            if original.format not in {"JPEG", "PNG", "WEBP"} or getattr(original, "n_frames", 1) != 1:
                raise ValueError("Selecione uma imagem PNG, JPEG ou WebP estática.")
            if original.width * original.height > LIMIT_PIXELS:
                raise ValueError("Imagem acima de 20 megapixels.")
            image = ImageOps.exif_transpose(original).convert("RGB")
        variants = {}
        for key, dimensions in VARIANTS.items():
            frame = ImageOps.fit(image, dimensions, Image.Resampling.LANCZOS, centering=getattr(data, key).ratio())
            output = BytesIO()
            frame.save(output, "WEBP", quality=88, method=4)
            variants[key] = output.getvalue()
        return variants
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Base64Error) as error:
        raise ValueError("Não foi possível ler a imagem. Verifique o arquivo.") from error


def register_campaign_art(app, store):
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS campaign_art (
            series INTEGER PRIMARY KEY CHECK(series BETWEEN 0 AND 5),
            revision TEXT NOT NULL,
            episode TEXT NOT NULL,
            time TEXT NOT NULL,
            source TEXT NOT NULL,
            tile BLOB NOT NULL,
            hero BLOB NOT NULL
        )""")

    def check_series(series):
        if not 0 <= series < 6:
            raise HTTPException(404, "Campanha não encontrada.")

    def require_host(request):
        if not request.state.is_local:
            raise HTTPException(403, "Importe quadros pelo computador.")

    def describe(row):
        info = dict(row)
        route = f"/api/campaign/art/{info['series']}"
        for variant in VARIANTS:
            info[variant] = f"{route}/{variant}?v={info['revision']}"
        return info

    @app.get("/api/campaign/art")
    def campaign_art():
        with store.connect() as db:
            rows = db.execute("SELECT series,revision,episode,time,source FROM campaign_art ORDER BY series").fetchall()
        return {"items": [describe(row) for row in rows]}

    @app.put("/api/campaign/art/{series}")
    def import_campaign_art(series: int, data: ArtImport, request: Request):
        require_host(request)
        check_series(series)
        try:
            images = render_variants(data)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        revision = sha256(images["tile"] + images["hero"]).hexdigest()[:20]
        info = dict(series=series, revision=revision, episode=data.episode.strip(), time=data.time.strip(), source=data.source.strip())
        with store.connect() as db:
            db.execute("""INSERT INTO campaign_art VALUES(:series,:revision,:episode,:time,:source,:tile,:hero)
                ON CONFLICT(series) DO UPDATE SET revision=excluded.revision,
                episode=excluded.episode,time=excluded.time,source=excluded.source,tile=excluded.tile,hero=excluded.hero""",
                info | images)
        return describe(info)

    @app.delete("/api/campaign/art/{series}", status_code=204)
    def clear_campaign_art(series: int, request: Request):
        require_host(request)
        check_series(series)
        with store.connect() as db:
            db.execute("DELETE FROM campaign_art WHERE series=?", (series,))
        return Response(status_code=204)

    @app.get("/api/campaign/art/{series}/{variant}")
    def serve_campaign_art(series: int, variant: Literal["tile", "hero"]):
        check_series(series)
        with store.connect() as db:
            row = db.execute(f"SELECT {variant} FROM campaign_art WHERE series=?", (series,)).fetchone()
        if row is None:
            raise HTTPException(404, "Quadro não importado.")
        return Response(row[0], media_type="image/webp", headers={"Cache-Control": "private, max-age=3600"})
