"""Probe installed packages from outside the checkout, using loopback only."""

import os
import secrets
import socket
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from time import monotonic, sleep

from docker_smoke_test import TRIPS, check, create_trip, login, request, verify_trip

# Executed by the target interpreter with -I. No checkout on sys.path.
PROBE = """
import asyncio, json, os, sys, sysconfig
from importlib import import_module, metadata, util
from pathlib import Path
from sillycation.adapters.ui import client

dist = metadata.distribution("sillycation")
site = Path(sysconfig.get_path("purelib")).resolve()
if sys.prefix == sys.base_prefix or dist.version != sys.argv[1]:
    raise RuntimeError("Unexpected install environment or version")
if json.loads(dist.read_text("direct_url.json")).get("dir_info", {}).get("editable"):
    raise RuntimeError("Editable install")
for path in dist.files:
    if path.parts[0] == "sillycation" and path.suffix == ".py":
        module = ".".join(path.with_suffix("").parts)
        spec = util.find_spec(module)
        if not spec or not Path(spec.origin).resolve().is_relative_to(site):
            raise RuntimeError("Import outside virtual environment")
for name in ("domain.trip", "application.ports.repositories",
             "adapters.persistence.tables", "adapters.api.authentication",
             "adapters.ui.app", "__main__"):
    import_module("sillycation." + name)
if any(util.find_spec(n) for n in ("pytest", "poetry", "mypy", "ruff")):
    raise RuntimeError("Development tools present")
result = asyncio.run(client.request("POST", "auth/login", body=json.load(sys.stdin)))
if not result.get("access_token"):
    raise RuntimeError("Installed UI client cannot authenticate")
print("Installed imports, metadata and UI client login OK:", site)
"""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def get(port: int, path: str) -> bytes:
    conn = HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        check(response.status == 200, "HTTP probe failed")
        return response.read()
    finally:
        conn.close()


@contextmanager
def server(
    folder: Path, python: Path, env: dict[str, str], port: int, path: str, *args: str
) -> Iterator[None]:
    process = subprocess.Popen(
        [python, "-I", "-m", *args],
        cwd=folder,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = monotonic() + 60
        while monotonic() < deadline:
            check(process.poll() is None, f"{args[0]} exited during startup")
            try:
                if get(port, path):
                    break
            except (OSError, HTTPException):
                pass
            sleep(0.25)
        else:
            raise TimeoutError(f"{args[0]} startup")
        yield
        check(process.poll() is None, "Service stopped unexpectedly")
    finally:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
        with socket.socket() as sock:
            sock.settimeout(2)
            check(sock.connect_ex(("127.0.0.1", port)) != 0, "Port still listening")


def smoke(folder: Path, python: Path, version: str, assets: set[str]) -> None:
    import json

    api = free_port()
    ui = free_port()
    while ui == api:
        ui = free_port()
    env = dict(
        PATH=str(python.parent) + os.pathsep + os.defpath,
        HOME=str(folder),
        SILLYCATION_AUTH_ENABLED="1",
        SILLYCATION_AUTH_SECRET=secrets.token_urlsafe(32),
        SILLYCATION_DATABASE_URL="sqlite:///" + str(folder / "db.sqlite"),
        SILLYCATION_API_URL=f"http://127.0.0.1:{api}/api/v1/",
        SILLYCATION_UI_PORT=str(ui),
        NICEGUI_STORAGE_PATH=str(folder / "nicegui"),
    )
    credentials = {"username": "smoke", "password": secrets.token_urlsafe(24)}
    backend = (
        "uvicorn",
        "sillycation.adapters.api.app:create_app",
        "--factory",
        "--host",
        "127.0.0.1",
        "--port",
        str(api),
        "--no-proxy-headers",
    )
    with server(folder, python, env, api, "/openapi.json", *backend):
        check(
            request(api, "/openapi.json", 200)["info"]["version"] == version,
            "OpenAPI version mismatch",
        )
        trip = create_trip(api, credentials)
        token = login(api, credentials)
        dashboard = request(
            api, TRIPS + "/" + trip["id"] + "/dashboard", 200, token=token
        )
        check(
            dashboard["viewer_id"] == trip["creator_id"],
            "Unexpected dashboard identity",
        )
        # In external API mode the combined entry point starts just the UI.
        with server(folder, python, env, ui, "/accesso", "sillycation"):
            for name in assets:
                expected = (
                    Path(__file__).resolve().parents[1]
                    / "sillycation/adapters/ui/assets"
                    / name
                )
                check(
                    get(ui, "/assets/" + name) == expected.read_bytes(), "Asset differs"
                )
            subprocess.run(
                [python, "-I", "-c", PROBE, version],
                cwd=folder,
                env=env,
                input=json.dumps(credentials),
                text=True,
                timeout=60,
                check=True,
            )
    with server(folder, python, env, api, "/openapi.json", *backend):
        verify_trip(api, login(api, credentials), trip)
    print(
        "OpenAPI, 401, registration, trip, dashboard, assets, restart and shutdown OK"
    )
