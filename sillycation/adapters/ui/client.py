"""Server-side HTTP client. Only the signed session identifier reaches the browser."""

import os
from dataclasses import dataclass, field
from time import monotonic
from typing import Any

import httpx
from nicegui import app

API_URL = os.getenv("SILLYCATION_API_URL", "http://127.0.0.1:8000/api/v1/")
ERRORS = {
    401: "Sessione scaduta. Accedi di nuovo.",
    403: "Non hai il permesso per questa operazione.",
    404: "Risorsa non trovata. Controlla il codice o il collegamento.",
    409: "Operazione non più disponibile. Aggiorna la pagina e riprova.",
    422: "Controlla i campi obbligatori e le date.",
    429: "Troppi tentativi. Attendi un minuto prima di riprovare.",
}


class ApiError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


class SessionExpired(ApiError):
    pass


@dataclass
class Session:
    username: str
    token: str = field(repr=False)
    expires: float


_sessions: dict[str, Session] = {}


def current() -> Session | None:
    for key, session in list(_sessions.items()):
        if monotonic() >= session.expires:
            del _sessions[key]
    return _sessions.get(app.storage.browser["id"])


def logout(session: Session) -> None:
    if current() is session:
        del _sessions[app.storage.browser["id"]]


def http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=API_URL, trust_env=False, timeout=8)


async def request(
    method: str,
    path: str,
    session: Session | None = None,
    body: dict[str, Any] | None = None,
) -> Any:
    headers = {}
    if session is not None:
        # A stale tab must never act on behalf of the next signed-in user.
        if current() is not session:
            raise SessionExpired(ERRORS[401], 401)
        headers["Authorization"] = f"Bearer {session.token}"
    try:
        async with http_client() as client:
            response = await client.request(method, path, headers=headers, json=body)
    except httpx.RequestError:
        raise ApiError(
            "Server non raggiungibile. Verifica la connessione e riprova."
        ) from None
    status = response.status_code
    if not response.is_success:
        message = ERRORS.get(status, "Servizio temporaneamente non disponibile.")
        if status == 401 and session:
            logout(session)
            raise SessionExpired(message, status)
        elif status == 401:
            message = "Username o password errati."
        elif status == 409:
            if path == "users":
                message = "Username o email già in uso."
            elif path == "trips" or path.endswith("/approve"):
                message = "Verifica che il viaggio sia pianificabile e che le date non si sovrappongano ad altri viaggi."
            elif path == "join-requests":
                message = "Viaggio non disponibile, iscrizione già presente o richiesta in attesa."
        raise ApiError(message, status)
    return response.json() if response.content else None


async def login(username: str, password: str) -> None:
    result = await request(
        "POST", "auth/login", body={"username": username, "password": password}
    )
    _sessions[app.storage.browser["id"]] = Session(
        username, result["access_token"], monotonic() + result["expires_in"]
    )
