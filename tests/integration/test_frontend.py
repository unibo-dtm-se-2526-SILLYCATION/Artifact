"""Exercise NiceGUI callbacks against the real ASGI API with isolated SQLite."""

import asyncio
import sys
from pathlib import Path
from secrets import token_urlsafe

import httpx
import pytest
from fastapi.testclient import TestClient
from nicegui import ui
from nicegui.testing.user_simulation import user_simulation

from sillycation.adapters.api.app import create_app
from sillycation.adapters.ui import client
from tests.integration.api.test_persistent_trip_workflow import create_trip, credentials
from tests.integration.api.test_http_authentication import PASSWORD

MAIN = Path(client.__file__).with_name("__main__.py")


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("SILLYCATION_AUTH_ENABLED", "1")
    monkeypatch.setenv("SILLYCATION_AUTH_SECRET", token_urlsafe(32))
    monkeypatch.setenv("NICEGUI_STORAGE_PATH", str(tmp_path / "storage"))
    backend = create_app(database_url=f"sqlite:///{tmp_path / 'test.db'}")

    def connect():
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=backend), base_url="http://test/api/v1/"
        )

    monkeypatch.setattr(client, "http_client", connect)
    monkeypatch.setattr(client, "_sessions", {})
    # NiceGUI removes page modules and their parent packages on teardown.
    # Restore them so later tests still see the original application classes.
    packages = {
        key: module
        for key, module in sys.modules.items()
        if key == "sillycation" or key.startswith("sillycation.")
    }
    yield backend
    sys.modules.update(packages)


def test_sign_in_and_logout(api):
    async def scenario():
        async with (
            api.router.lifespan_context(api),
            user_simulation(main_file=MAIN) as user,
        ):
            await user.open("/")
            await user.should_see("Bentornato, complice.", retries=30)
            await user.open("/guida")
            await user.should_see("Una vacanza. Tutte le prove.", retries=30)
            await user.open("/iscrizione")
            user.find("Username").type("Ada")
            user.find("Email").type("ada@example.org")
            user.find("Password").type("vacanza")
            user.find("Crea account").click()
            await user.should_see("Account creato", retries=30)
            user.find("Username").type("Ada")
            user.find("Password").type("vacanza")
            user.find("Accedi").click()
            await user.should_see("Esci", retries=30)
            assert "access_token" not in str(user.http_client.cookies)
            await user.open("/viaggi/nuovo")
            user.find("Nome del viaggio").type("Weekend")
            user.find("Data di inizio").type("2025-01-01")
            user.find("Data di fine").type("2025-01-02")
            user.find("Crea viaggio").click()
            await user.should_see("Inviti e richieste", retries=30)
            await user.should_see("Per partire servono almeno due", retries=30)
            user.find("Inviti e richieste").click()
            await user.should_see("CODICE INVITO", retries=30)
            await user.open("/viaggi")
            await user.should_see("Weekend", retries=30)
            user.find("Esci").click()
            await user.should_see("Bentornato, complice.", retries=30)
            assert not client._sessions
            await user.open("/viaggi")
            await user.should_see("Bentornato, complice.", retries=30)

    asyncio.run(scenario())


async def sign_in(user, username):
    await user.open("/accesso")
    user.find("Username").type(username)
    user.find("Password").type(PASSWORD)
    user.find("Accedi").click()
    await user.should_see("Dove la facciamo", retries=30)


async def confirm(user, label):
    await user.should_see(kind=ui.button, content=label, retries=30)
    user.find(kind=ui.button, content=label).click()
    await user.should_see("Conferma", retries=30)
    user.find("Conferma").click()


def test_expired_session_does_not_send_a_join_request(api):
    with TestClient(api) as backend:
        credentials(backend, "Max")

        async def scenario():
            async with user_simulation(main_file=MAIN) as user:
                await sign_in(user, "Max")
                await user.open("/partecipa")
                user.find("Codice invito").type("INVITO")
                (session,) = client._sessions.values()
                session.expires = 0
                user.find("Richiedi accesso").click()
                await user.should_see("La sessione è scaduta", retries=30)
                assert not client._sessions

        asyncio.run(scenario())


def test_trip_workflow(api):
    with TestClient(api) as backend:
        _, owner = credentials(backend, "Ada")
        credentials(backend, "Max")
        trip, path, code = create_trip(backend, owner)
        url = f"/viaggio/{trip['id']}"

        async def scenario():
            async with user_simulation(main_file=MAIN) as user:
                await sign_in(user, "Max")
                await user.open("/partecipa")
                user.find("Codice invito").type(code)
                user.find("Richiedi accesso").click()
                await user.should_see("Richiesta inviata.", retries=30)
                await user.open(url)
                await user.should_see("Non hai il permesso", retries=30)
                user.find("Esci").click()
                await user.should_see("Bentornato", retries=30)
                await sign_in(user, "Ada")
                await user.open(url + "/compagnia")
                await user.should_see("Max", retries=30)
                user.find(kind=ui.button, content="Approva").click()
                await user.should_see("Partecipanti · 2", retries=30)
                await user.open(url)
                await confirm(user, "Avvia viaggio")
                await user.should_see("Nuovo episodio", retries=30)
                await user.open(url + "/classifica")
                await user.should_see("Classifica provvisoria", retries=30)
                await user.open(url + "/episodio/nuovo")
                user.find("Titolo dell'episodio").type("Passaporto")
                user.find("Che cosa è successo").type("Dimenticato in albergo")
                user.find(ui.select).click()
                user.find("Max").click()
                user.find("Data dell'episodio").type("2000-01-01")
                user.find("Salva bozza").click()
                await user.should_see("Ancora tra noi.", retries=30)
                user.find("Modifica la bozza").click()
                await user.should_see("Mettiamolo a verbale.", retries=30)
                user.find("Titolo dell'episodio").type(" perso")
                user.find("Salva bozza").click()
                await user.should_see("Ancora tra noi.", retries=30)
                await user.should_see("Passaporto perso", retries=30)
                await confirm(user, "Invia al gruppo")
                await user.should_see("IL TUO VERDETTO", retries=30)
                user.find("4 · Ma davvero?").click()
                await confirm(user, "Invia voto")
                await user.should_see("VERDETTO DEFINITIVO", retries=30)
                await user.should_see("4 / 5", retries=30)
                await user.open(url)
                await user.should_see("Passaporto perso", retries=30)
                await confirm(user, "Concludi viaggio")
                await user.should_see("CLASSIFICA FINALE", retries=30)
                await confirm(user, "Archivia viaggio")
                await user.should_see("Acqua passata.", retries=30)
                await user.should_see("Roma", retries=30)
                await user.open(url)
                await user.should_see("Archiviato", retries=30)
                await user.should_not_see("Nuovo episodio")

        asyncio.run(scenario())
        result = backend.get(path + "/dashboard", headers=owner).json()
        assert result["trip"]["status"] == "ARCHIVED"
        assert result["ranking"][0]["score"] == "4"
