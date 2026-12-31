# Run the Sillycation API with Docker

Run commands from the Artifact root with Docker Engine, the Compose plugin
(with `up --wait` support) and Buildx available. The host needs a free
loopback port and network access for the first build. Python 3 on the host
is only used by the optional key generation example. The container runs
the backend alone by default. An optional Compose file adds NiceGUI.

## Add the NiceGUI frontend

Follow [local configuration](#local-configuration) below first. From the
repository root, use the same Compose files for startup and shutdown.

```sh
docker compose -f compose.yaml -f compose.frontend.yaml up --build -d --wait
docker compose -f compose.yaml -f compose.frontend.yaml ps
docker compose -f compose.yaml -f compose.frontend.yaml down
```

Open [NiceGUI](http://127.0.0.1:8080) after startup and before shutdown.
The frontend uses the same image as the backend and calls
`http://backend:8000/api/v1/` over the Compose network. Only the backend
receives the signing key and mounts the SQLite volume. The frontend
waits for the backend health check. Set `SILLYCATION_UI_HOST_PORT` to change
the published UI port. The base file remains usable for backend-only smoke tests.

## Local configuration

Compose reads `.env` in the project directory. Keep it private and out of Git.
Use a fresh random 32-byte key encoded as unpadded base64url. The following
example creates a new file with owner-only permissions and refuses to replace
an existing file. If you already have one, merge the settings from
`.env.example` manually and keep your key. Exported shell variables take
precedence over the file.

```sh
python3 - <<'PY'
import os
import secrets
from pathlib import Path

template = Path(".env.example").read_text()
key = secrets.token_urlsafe(32)
with os.fdopen(os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
    out.write(template.replace("SILLYCATION_AUTH_SECRET=", "SILLYCATION_AUTH_SECRET=" + key))
PY
```

Compose enables authentication and requires a nonempty `SILLYCATION_AUTH_SECRET`.
The API validates the key and accepts `SILLYCATION_AUTH_TTL_SECONDS` from
1 through 3600 (default 900). Changing the key invalidates outstanding tokens.
The key is supplied at runtime. Anyone with access to the Docker daemon may
read container environment variables. Avoid publishing full inspect output,
expanded Compose configuration, tokens or passwords.

## Build and start

```sh
docker compose config --quiet
docker compose build backend
docker compose up -d --wait
docker compose ps
docker compose logs backend
```

For a clean dependency build use `docker compose build --no-cache backend`.
The Dockerfile pins the Python 3.13 Slim Bookworm multi-platform index.
Refresh the digest deliberately when updating Python. The builder installs
Poetry 2.2.1, the locked main group and the project wheel. The final stage
copies the virtual environment and runs Uvicorn as UID/GID 10001 with one
worker and proxy headers disabled.

Open [Swagger UI](http://127.0.0.1:8000/docs) or the
[OpenAPI schema](http://127.0.0.1:8000/openapi.json).
The HTTP health check requests the schema. Exercise authenticated operations
separately to check database access. The API prefix is `/api/v1`.

If port 8000 is occupied, set `SILLYCATION_HOST_PORT=18000` in `.env` and
repeat `docker compose up -d --wait`. Use that port in the URLs above.
The host binding stays on 127.0.0.1. This setup targets local use.
Public hosting requires a separate TLS and proxy configuration review.

## Stop, restart and preserve data

```sh
docker compose stop
docker compose up -d --wait
docker compose down
docker compose up -d --wait
```

`stop` keeps the container. `down` removes it and the project network.
Both keep the project-scoped `sillycation_data` volume mounted at `/data`.
Use the same Compose project name and Docker context to reopen the same
database. Changing the project name selects a different volume.

**Data loss warning.** `docker compose down --volumes` also deletes the
project volume, including accounts, trips and login attempt records. Use
this only when intentionally discarding an isolated test project.

The SQLite URL is `sqlite:////data/sillycation.db`. Startup creates missing
tables and preserves existing rows. Schema migrations and backups require
separate planning. For permission errors, check that UID 10001 can write
the directory and SQLite side files. Avoid mounting a personal database.
If startup fails, check the Docker context, port availability, key format,
TTL and backend logs before retrying. Recreate the service with `up -d --wait`
after configuration changes.

## Backend verification on 28 December 2026

The native Linux AMD64 test used Docker Desktop on an Intel Mac, Engine
29.10.2, Compose 5.8.1 and Python 3.13.18 inside the image. Standard and
no-cache builds passed. The package imported outside the working directory
without PYTHONPATH, and pip reported consistent dependencies. The process
ran as 10001:10001 and created the SQLite file inside the mode 0750 directory.

To repeat the smoke test, choose a fresh Compose project name (set
`COMPOSE_PROJECT_NAME` for the whole session), a free host port and a test key.
Use only disposable accounts. The checks followed the existing public API
workflows in [the integration tests](../tests/integration/api/test_persistent_trip_workflow.py).

1. Wait for healthy status. Swagger and OpenAPI returned 200. The schema
   included registration, login, trips and episode reads. Anonymous
   `GET /api/v1/trips` returned 401.
2. Register a username, email and password with `POST /api/v1/users` (201).
   Send username and password to `POST /api/v1/auth/login` (200).
   Use the returned access token as a Bearer token for the remaining requests.
3. Send `{"name":"Roma","start_date":"2000-01-01","end_date":"2000-01-01"}`
   to `POST /api/v1/trips` (201). Compare the creator with the registered
   user and record the trip ID and the response from `GET /api/v1/trips`.
4. Record `docker compose ps -q backend`. Stop and start the service as above.
   Log in again and compare the entire list. The same container
   (`398da0e65657`) returned the same PLANNED trip.
5. Run `down` without volume deletion and bring the project up again.
   A new container (`38adfc430efa`) mounted the same volume. A fresh login
   returned the identical list, including trip ID, creator, dates and status.

Compose rejected an empty key. A malformed key and TTL 3601 each prevented
API startup. Checks of image metadata, history, layers and the exported
filesystem found no local database, private key or development toolchain.
The test logs contained no test password, signing key or issued token.
The disposable project and its volume were removed after verification.

Buildx also built the Linux ARM64 image under emulation on the same Intel
Mac. The running container reported aarch64 and returned HTTP 200 from
`/openapi.json`. Native ARM64 hardware and the complete ARM64 authentication
and persistence workflow remain unverified. Emulated startup may take longer
than the default Compose health check window.

## Automated backend smoke test

From the repository root, with Python 3.11+ and Docker Compose available,
run the same command used after Core CI on PRs, master pushes and manual
CI dispatches.

```sh
python3 -u scripts/docker_smoke_test.py
```

Use a local Linux AMD64 Docker engine. The script uses the standard
library and the checked-in Dockerfile and compose.yaml. It ignores the
personal .env and Compose overrides. Each project name combines a smoke
prefix, run ID, attempt and random suffix. A free loopback port is selected
before startup. A port collision fails the run. The temporary JWT key
is passed at runtime. A disposable account uses a random password.
The script keeps response bodies, credentials and Docker output out of
logs. Anyone with daemon access can still inspect the runtime environment.

1. Validate Compose silently and check the isolated named volume. Build
   locally within 600 seconds. Wait up to 90 seconds for health per start.
   Verify the image platform, UID 10001 and the actual mount at /data.
2. Check OpenAPI methods and anonymous rejection (401). Register (201),
   log in (200), use the bearer JWT to create a trip (201) and read the
   list (200). HTTP operations have a ten-second socket timeout.
3. Stop and start the same container. Log in again and compare the entire
   trip summary, including both IDs, dates, name and status.
4. Remove the container while retaining SQLite. Require a different
   container ID with the same volume. Repeat login and the same comparison.

A failed HTTP expectation, transport error, inconsistent data or failed
Docker command exits nonzero. Inspect the reported phase and project ID.
Avoid printing expanded configuration or tokens. Cleanup runs on normal
exit and exceptions. It checks project labels and the expected volume,
then removes the project's containers, network, volume and local service
image. No global pruning occurs. A hard kill or lost daemon can prevent
cleanup. Inspect the recorded project and its labels before removing any
leftovers. Never apply volume deletion to a personal project.

This check covers the AMD64 backend only. Python on macOS ARM64 and
emulated Linux ARM64 startup provide separate evidence. Native Linux
ARM64 remains open. See the [separate UI checks](frontend.md). The Python timeout
from #53 remains unexplained. Release publication remains suspended.
