"""Shared guards for protected pages and trip-specific navigation."""

import re
from collections.abc import Awaitable, Callable

from fastapi.responses import RedirectResponse
from nicegui import ui

from sillycation.adapters.ui.client import (
    ApiError,
    Session,
    SessionExpired,
    current,
    request,
)
from sillycation.adapters.ui.components import heading, link, note
from sillycation.adapters.ui.layout import shell
from sillycation.adapters.ui.models import Dashboard


async def protected(
    render: Callable[[Session], Awaitable[None]],
) -> RedirectResponse | None:
    session = current()
    if not session:
        return RedirectResponse("/accesso")
    try:
        await render(session)
    except SessionExpired:
        return RedirectResponse("/accesso?scaduta=true")
    except ApiError as error:
        with shell("trips", "I miei viaggi"):
            heading("Qualcosa è andato storto.")
            note(str(error))
            link("Torna ai viaggi", "/viaggi")
    return None


def trip_page(
    suffix: str, active: str, render: Callable[[Session, Dashboard], None]
) -> None:
    @ui.page("/viaggio/{trip_id}" + suffix, response_timeout=20)
    async def page(trip_id: str):
        async def show(session: Session) -> None:
            data = await dashboard(session, trip_id)
            with shell(active, data.trip.name, data.trip.url):
                render(session, data)

        return await protected(show)


async def dashboard(session: Session, trip_id: str) -> Dashboard:
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", trip_id):
        raise ApiError("Identificativo del viaggio non valido.")
    result = await request("GET", f"trips/{trip_id}/dashboard", session)
    return Dashboard.model_validate(result)
