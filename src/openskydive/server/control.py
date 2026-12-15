"""Owner-only local control channel between `openskydive mcp` and a running brain.

POSIX: a Unix socket in ~/.openskydive, which must be private (0700).

Windows has no Unix sockets in asyncio, so the brain listens on an ephemeral
loopback TCP port and writes that port with a random 256-bit token to
~/.openskydive/control-<port>.json. The user profile's ACL keeps the file
readable by this user only, and every request must carry the token, so
another local user (or a web page reaching 127.0.0.1) cannot drive the brain.
"""
from __future__ import annotations

import asyncio
import hmac
import json
import os
import secrets
import sys
from contextlib import asynccontextmanager
from pathlib import Path

WINDOWS = sys.platform == "win32"


def control_dir() -> Path:
    directory = Path.home() / ".openskydive"
    directory.mkdir(mode=0o700, exist_ok=True)
    if not WINDOWS:
        info = directory.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("~/.openskydive must be private (0700)")
    return directory


def control_path(port: int) -> Path:
    """Unix socket (POSIX) or the port-and-token file (Windows) for `port`."""
    return control_dir() / (f"control-{port}.json" if WINDOWS else f"control-{port}.sock")


def check_token(request: dict, token: str | None) -> None:
    """Pop and verify the request's token. Raises ValueError on a mismatch."""
    given = request.pop("token", None)
    if token is None:
        return
    if not isinstance(given, str) or not hmac.compare_digest(given.encode(), token.encode()):
        raise ValueError("control token mismatch")


@asynccontextmanager
async def control_server(handle, path: Path):
    """Serve `handle(reader, writer, token)` on the control channel at `path`."""
    if not WINDOWS:
        async def unix_handle(reader, writer):
            await handle(reader, writer, None)

        async with await asyncio.start_unix_server(unix_handle, str(path)):
            yield
        return

    token = secrets.token_hex(32)

    async def tcp_handle(reader, writer):
        await handle(reader, writer, token)

    server = await asyncio.start_server(tcp_handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"port": port, "token": token}), encoding="utf-8")
    os.replace(tmp, path)
    try:
        async with server:
            yield
    finally:
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("token") == token:
                path.unlink()
        except (OSError, ValueError):
            pass


async def open_control(path: Path, limit: int = 16 << 20):
    """Connect to a brain's control channel. Returns (reader, writer, auth fields).

    Raises FileNotFoundError or ConnectionRefusedError when no brain is listening.
    """
    if not WINDOWS:
        reader, writer = await asyncio.open_unix_connection(str(path), limit=limit)
        return reader, writer, {}
    try:
        info = json.loads(Path(path).read_text(encoding="utf-8"))
        port, token = int(info["port"]), str(info["token"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise FileNotFoundError(f"no brain control file at {path}") from exc
    reader, writer = await asyncio.open_connection("127.0.0.1", port, limit=limit)
    return reader, writer, {"token": token}
