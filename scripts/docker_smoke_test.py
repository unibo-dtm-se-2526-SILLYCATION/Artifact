"""Exercise the real Compose backend from the repository root."""

import json
import os
import secrets
import socket
import subprocess
import sys
from http.client import HTTPConnection
from time import monotonic
from typing import Any
from uuid import UUID

API = "/api/v1"
TRIPS = API + "/trips"
LOGIN = API + "/auth/login"
USERS = API + "/users"


def check(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def request(
    port: int, path: str, expected: int, body: dict | None = None, token: str = ""
) -> Any:
    conn = HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    method = "POST" if body is not None else "GET"
    try:
        conn.request(
            method, path, json.dumps(body) if body is not None else None, headers
        )
        response = conn.getresponse()
        check(
            response.status == expected,
            f"{method} {path} expected {expected}, received {response.status}",
        )
        return json.load(response)
    finally:
        conn.close()


def login(port: int, credentials: dict) -> str:
    auth = request(port, LOGIN, 200, credentials)
    token = auth["access_token"]
    check(
        auth["token_type"] == "bearer" and len(token.split(".")) == 3,
        "Invalid JWT response",
    )
    return token


def verify_trip(port: int, token: str, trip: dict) -> None:
    check(request(port, TRIPS, 200, token=token) == [trip], "Stored trip differs")


def create_trip(port: int, credentials: dict) -> dict:
    paths = request(port, "/openapi.json", 200)["paths"]
    for path, method in [
        (USERS, "post"),
        (LOGIN, "post"),
        (TRIPS, "post"),
        (TRIPS, "get"),
    ]:
        check(method in paths[path], f"Missing {method} {path}")
    request(port, TRIPS, 401)
    user = request(port, USERS, 201, {**credentials, "email": "smoke@example.org"})
    token = login(port, credentials)
    payload = {"name": "Roma", "start_date": "2000-01-01", "end_date": "2000-01-01"}
    trip = request(port, TRIPS, 201, payload, token)
    check(
        UUID(user["id"]).version == 4 and UUID(trip["id"]).version == 4, "Invalid IDs"
    )
    check(
        trip["creator_id"] == user["id"]
        and trip["status"] == "PLANNED"
        and payload.items() <= trip.items(),
        "Unexpected trip fields",
    )
    # GET returns TripSummaryResponse without the creation-only description.
    summary = dict(payload, id=trip["id"], creator_id=user["id"], status="PLANNED")
    verify_trip(port, token, summary)
    return summary


def main() -> None:
    started = monotonic()
    run = os.getenv("GITHUB_RUN_ID", "local")
    attempt = os.getenv("GITHUB_RUN_ATTEMPT", "1")
    project = f"smoke-{run}-{attempt}-{secrets.token_hex(8)}"
    print(f"Project {project}")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COMPOSE_", "SILLYCATION_"))
    }
    env.update(
        DOCKER_DEFAULT_PLATFORM="linux/amd64",
        SILLYCATION_HOST_PORT=str(port),
        SILLYCATION_AUTH_SECRET=secrets.token_urlsafe(32),
    )
    compose = ["compose", "--env-file", os.devnull, "-f", "compose.yaml", "-p", project]

    def docker(*args: str, timeout: int = 60) -> str:
        # Never forward expanded configuration, container logs or environment.
        operation = args[len(compose)] if args[0] == "compose" else args[0]
        if operation in ("up", "stop", "rm", "build", "down"):
            print(f"Compose {operation}")
        result = subprocess.run(
            ["docker", *args], env=env, capture_output=True, text=True, timeout=timeout
        )
        check(
            result.returncode == 0,
            f"Docker {operation} failed ({result.returncode})",
        )
        return result.stdout.strip()

    def dc(*args: str, timeout: int = 60) -> str:
        return docker(*compose, *args, timeout=timeout)

    volume = project + "_sillycation_data"
    dc("config", "--quiet")
    config = json.loads(dc("config", "--format", "json"))
    data = config["volumes"]["sillycation_data"]
    mounts = config["services"]["backend"]["volumes"]
    check(
        config["name"] == project
        and set(config["services"]) == {"backend"}
        and list(config["volumes"]) == ["sillycation_data"]
        and data["name"] == volume
        and not data.get("external")
        and len(mounts) == 1
        and mounts[0]["type"] == "volume"
        and mounts[0]["source"] == "sillycation_data"
        and mounts[0]["target"] == "/data",
        "Unsafe Compose project or mount",
    )
    label = "label=com.docker.compose.project=" + project

    def resources() -> list[str]:
        return [
            docker(*cmd, "--filter", label)
            for cmd in [("ps", "-aq"), ("network", "ls", "-q"), ("volume", "ls", "-q")]
        ]

    check(
        not any(resources())
        and volume not in docker("volume", "ls", "-q").splitlines(),
        "Project already exists",
    )

    def healthy() -> str:
        dc(
            "up",
            "-d",
            "--no-build",
            "--wait",
            "--wait-timeout",
            "90",
            "backend",
            timeout=120,
        )
        cid = dc("ps", "-q", "backend")
        check(bool(cid), "Missing backend")
        mount = docker("inspect", "--format", "{{json .Mounts}}", cid)
        actual = json.loads(mount)
        check(
            len(actual) == 1
            and actual[0]["Name"] == volume
            and actual[0]["Destination"] == "/data",
            "Unexpected volume",
        )
        check(
            dc("exec", "-T", "backend", "id", "-u") == "10001", "Unexpected backend UID"
        )
        print(f"Healthy {cid[:12]} UID 10001")
        return cid

    try:
        before = monotonic()
        dc("build", "backend", timeout=600)
        print(f"Build {monotonic() - before:.1f}s")
        first = healthy()
        image = docker("inspect", "--format", "{{.Image}}", first)
        check(
            docker("image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image)
            == "linux/amd64",
            "Wrong platform",
        )
        credentials = {"username": "smoke", "password": secrets.token_urlsafe(24)}
        trip = create_trip(port, credentials)
        print("OpenAPI, 401, registration, login and trip verified")
        dc("stop", "backend")
        check(healthy() == first, "Container changed during restart")
        verify_trip(port, login(port, credentials), trip)
        print("Restart preserved trip")
        dc("rm", "-s", "-f", "backend")
        check(healthy() != first, "Container was not replaced")
        verify_trip(port, login(port, credentials), trip)
        print("Recreation preserved trip")
    finally:
        owned = resources()
        check(
            project.startswith("smoke-")
            and owned[2] in ("", volume)
            and (
                volume not in docker("volume", "ls", "-q").splitlines()
                or owned[2] == volume
            ),
            "Refusing cleanup of unexpected volume",
        )
        dc("down", "--volumes", "--rmi", "local", timeout=90)
        check(not any(resources()), "Project resources remain")
        print(f"Cleaned {project} after {monotonic() - started:.1f}s")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(
            str(exc)
            if isinstance(exc, RuntimeError)
            else f"Smoke failed ({type(exc).__name__})"
        )
