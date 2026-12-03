"""Download complete card images on demand and keep a local copy."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException as HTTPReadError
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen


IMAGE_ROOT = "https://images.ygoprodeck.com/images"
IMAGE_FOLDERS = {"full": "cards", "small": "cards_small"}
MAX_IMAGE_BYTES = 1024 * 1024
MAX_PENDING_IMAGES = 64
JPEG_START = b"\xff\xd8\xff"

# These cards have no printed passcode. The key is the game's internal ID.
IMAGE_IDS_WITHOUT_PASSCODE = {
    4998: 10000000,  # Obelisk the Tormentor
    4999: 10000020,  # Slifer the Sky Dragon
    5000: 10000010,  # The Winged Dragon of Ra
    11927: 10000080,  # Sphere Mode
    12234: 10000090,  # Immortal Phoenix
}


class ImageQueueBusy(Exception):
    """The upstream or download queue is temporarily unavailable."""


def image_id(card_id, passcode):
    if type(passcode) is int and 0 < passcode < 100_000_000:
        return passcode
    return IMAGE_IDS_WITHOUT_PASSCODE.get(card_id)


class CardImageCache:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="card-image")
        self.lock = Lock()
        self.pending = {}
        self.missing_until = {}
        self.next_request_at = 0.0
        self.retry_at = 0.0

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)

    @staticmethod
    def _cached(path):
        try:
            if path.stat().st_size <= MAX_IMAGE_BYTES:
                data = path.read_bytes()
                if data.startswith(JPEG_START):
                    return data
        except OSError:
            pass
        return None

    @staticmethod
    def _write(path, data):
        temporary = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as output:
                temporary = Path(output.name)
                output.write(data)
            temporary.replace(path)
        except OSError:
            pass
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def _download(code, size):
        folder = IMAGE_FOLDERS[size]
        request = Request(f"{IMAGE_ROOT}/{folder}/{code}.jpg", headers={
            "User-Agent": "MillenniumCompanion/0.7.34",
            "Accept": "image/jpeg",
        })
        with urlopen(request, timeout=5) as response:
            if response.headers.get_content_type() != "image/jpeg":
                return None
            data = response.read(MAX_IMAGE_BYTES + 1)
        if len(data) <= MAX_IMAGE_BYTES and data.startswith(JPEG_START):
            return data
        return None

    def _load(self, key, path):
        cached = self._cached(path)
        if cached:
            return cached

        with self.lock:
            now = monotonic()
            if now < self.missing_until.get(key, 0.0):
                return None
            if now < self.retry_at:
                raise ImageQueueBusy
            scheduled = max(now, self.next_request_at)
            self.next_request_at = scheduled + 0.12
        if scheduled > now:
            sleep(scheduled - now)
        with self.lock:
            if monotonic() < self.retry_at:
                raise ImageQueueBusy

        try:
            data = self._download(*key)
        except HTTPError as error:
            missing = error.code in {404, 410}
            with self.lock:
                if missing:
                    self.missing_until[key] = monotonic() + 3600
                else:
                    self.retry_at = monotonic() + (30 if error.code == 429 else 10)
            error.close()
            if missing:
                return None
            raise ImageQueueBusy from error
        except (OSError, HTTPReadError) as error:
            with self.lock:
                self.retry_at = monotonic() + 10
            raise ImageQueueBusy from error

        if data:
            self._write(path, data)
        return data

    async def get(self, code, size):
        path = self.directory / size / f"{code}.jpg"
        cached = await asyncio.to_thread(self._cached, path)
        if cached:
            return cached

        key = (code, size)
        with self.lock:
            future = self.pending.get(key)
            created = future is None
            if created:
                if len(self.pending) >= MAX_PENDING_IMAGES:
                    raise ImageQueueBusy
                future = self.pool.submit(self._load, key, path)
                self.pending[key] = future
        if created:
            future.add_done_callback(lambda job: self._completed(key))
        return await asyncio.shield(asyncio.wrap_future(future))

    def _completed(self, key):
        with self.lock:
            self.pending.pop(key, None)
