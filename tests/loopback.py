"""Drop-in stand-ins for websockets' unix_serve / unix_connect.

Windows has no Unix sockets in asyncio, so tests serve on an ephemeral
127.0.0.1 port instead and look the port up by the "path" they were given.
Nothing leaves the loopback interface.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

_ports: dict[str, int] = {}


@asynccontextmanager
async def unix_serve(handler, path, **kwargs):
    async with serve(handler, "127.0.0.1", 0, **kwargs) as server:
        _ports[str(path)] = server.sockets[0].getsockname()[1]
        try:
            yield server
        finally:
            _ports.pop(str(path), None)


def unix_connect(path, uri: str = "ws://localhost/", **kwargs):
    port = _ports[str(path)]
    target = urlsplit(uri).path or "/"
    return connect(f"ws://127.0.0.1:{port}{target}", proxy=None, **kwargs)
