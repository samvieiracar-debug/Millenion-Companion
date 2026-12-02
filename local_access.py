"""Optional access from another device on the same private network."""
import hmac
import ipaddress
import secrets
import socket
import threading
import time
from urllib.parse import urlsplit

import uvicorn

from save_reader import now

PRIVATE_NETWORKS = tuple(map(ipaddress.ip_network, (
    "192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12",
)))
COOKIE = "millennium_pair"


def private_address(value):
    try:
        address = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:
        return False
    return any(address in network for network in PRIVATE_NETWORKS)


def lan_address():
    candidates = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        try:
            route.connect(("192.0.2.1", 9))
            candidates.append(route.getsockname()[0])
        except OSError:
            pass
    try:
        candidates.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    return next((address for address in candidates if private_address(address)), None)


def device_name(agent):
    platform = next((name for marker, name in (
        ("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"),
        ("Windows", "Windows"), ("Macintosh", "macOS"), ("Linux", "Linux"),
    ) if marker in agent), "Device")
    browser = next((name for marker, name in (
        ("Edg", "Edge"), ("Firefox", "Firefox"), ("CriOS", "Chrome"),
        ("Chrome", "Chrome"), ("Safari", "Safari"),
    ) if marker in agent), "Browser")
    return f"{platform} · {browser}"


class LocalAccess:
    def __init__(self, port):
        self.port = port
        self.address = None
        self.secret = ""
        self.server = None
        self.thread = None
        self.devices = {}
        self.lock = threading.RLock()

    def host_type(self, connection):
        host_header = connection.headers.get("host", "")
        try:
            host = urlsplit(f"http://{host_header}").hostname
        except ValueError:
            return None
        peer = connection.client.host if connection.client else ""
        if host in {"localhost", "127.0.0.1"} and peer in {"127.0.0.1", "::1"}:
            return "local"
        with self.lock:
            if self.server and host_header == f"{self.address}:{self.port}" and private_address(peer):
                return "lan"
        return None

    @staticmethod
    def same_origin(connection):
        origin = connection.headers.get("origin")
        return not origin or origin == f"http://{connection.headers.get('host', '')}"

    def valid_secret(self, value):
        with self.lock:
            return bool(self.secret and len(value) == len(self.secret)
                        and hmac.compare_digest(value.encode("utf-8"), self.secret.encode("ascii")))

    def seen(self, connection):
        stamp = time.monotonic()
        address = connection.client.host
        name = device_name(connection.headers.get("user-agent", ""))
        key = (address, name)
        with self.lock:
            self.devices = {
                key: value for key, value in self.devices.items() if stamp - value[0] < 60
            }
            self.devices[key] = (stamp, {"name": name, "address": address, "seen_at": now()})
            if len(self.devices) > 100:
                del self.devices[min(self.devices, key=lambda item: self.devices[item][0])]

    def state(self, local=True):
        with self.lock:
            enabled = bool(self.server)
            url = f"http://{self.address}:{self.port}/pair#{self.secret}" if enabled and local else None
            items = [
                entry for stamp, entry in sorted(self.devices.values(), key=lambda item: item[0], reverse=True)
                if time.monotonic() - stamp < 60
            ] if local else []
            return {"enabled": enabled, "url": url, "items": items, "local": local}

    def enable(self, app):
        with self.lock:
            if self.server:
                return
            if self.thread and self.thread.is_alive():
                raise OSError("Aguarde o encerramento da conexão anterior.")
            address = lan_address()
            if not address:
                raise OSError("Nenhum endereço IPv4 de rede privada encontrado.")
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                listener.bind((address, self.port))
                listener.listen()
            except OSError:
                listener.close()
                raise
            self.server = uvicorn.Server(uvicorn.Config(
                app, host=address, port=self.port, lifespan="off", access_log=False,
                log_level="warning", proxy_headers=False, timeout_graceful_shutdown=1,
            ))
            self.address = address
            self.secret = secrets.token_urlsafe(24)
            self.thread = threading.Thread(
                target=self.server.run, kwargs={"sockets": [listener]}, daemon=True
            )
            self.thread.start()

    def disable(self):
        with self.lock:
            if self.server:
                self.server.should_exit = True
            self.server = self.address = None
            self.secret = ""
            self.devices.clear()
            worker = self.thread
        if worker and worker is not threading.current_thread():
            worker.join(timeout=2)
