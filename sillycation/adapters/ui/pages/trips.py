"""Trip list, archive and registration forms."""

from nicegui import ui

from sillycation.adapters.ui.actions import action
from sillycation.adapters.ui.client import ApiError, Session, request
from sillycation.adapters.ui.components import badge, heading, link, note, text
from sillycation.adapters.ui.layout import shell
from sillycation.adapters.ui.models import Trip
from sillycation.adapters.ui.navigation import protected


def trip_card(trip: Trip) -> None:
    color, icon = {
        "PLANNED": ("lilac", "flight_takeoff"),
        "ACTIVE": ("lime", "beach_access"),
        "COMPLETED": ("coral", "local_activity"),
        "ARCHIVED": ("lilac", "inventory_2"),
    }[trip.status]
    with ui.element("article").classes("trip-card"):
        with ui.element("div").classes("trip-art " + color):
            ui.icon(icon).props('aria-hidden="true"')
            text("SOUVENIRS OF QUESTIONABLE CHOICES", "mono meta")
        with ui.element("div").classes("trip-card-body"):
            badge(trip.status)
            heading(trip.name, 2)
            text(trip.dates, "meta")
            link("Apri il viaggio", trip.url)


async def collection(session: Session, archived: bool = False) -> None:
    path = "trips?archived=true" if archived else "trips"
    trips = [Trip.model_validate(item) for item in await request("GET", path, session)]
    with shell(
        "archive" if archived else "trips", "Archivio" if archived else "I miei viaggi"
    ):
        text("RICORDI CON LE PROVE", "eyebrow mono")
        with ui.element("div").classes("page-heading"):
            with ui.element("div"):
                heading(
                    "Acqua passata. Figuracce eterne."
                    if archived
                    else "Dove la facciamo, stavolta?"
                )
                text(
                    "Viaggi archiviati, rigorosamente in sola lettura."
                    if archived
                    else "Le tue partenze e i loro discutibili sviluppi.",
                    "muted",
                )
            if not archived:
                with ui.element("div").classes("inline-row"):
                    link("Ho un codice", "/partecipa")
                    link("Crea un viaggio", "/viaggi/nuovo", "button primary")
        if not trips:
            with ui.element("div").classes("empty-state"):
                ui.icon("luggage")
                heading("Ancora tutti innocenti.", 2)
                text(
                    "Nessun viaggio archiviato."
                    if archived
                    else "Crea un viaggio o usa un codice invito per iniziare."
                )
        with ui.element("div").classes("trip-grid"):
            for trip in trips:
                trip_card(trip)


async def new_trip(session: Session) -> None:
    with shell("trips", "I miei viaggi / Nuovo viaggio"):
        heading("Si parte da una cattiva idea.")
        text("Dai un nome al viaggio. Le figuracce arriveranno da sole.", "muted")
        with ui.element("section").classes("panel form-panel"):
            name = ui.input("Nome del viaggio *").props("outlined").classes("w-full")
            description = (
                ui.textarea("Descrizione · facoltativa")
                .props("outlined autogrow")
                .classes("w-full")
            )
            with ui.element("div").classes("two-column"):
                start = ui.input("Data di inizio *").props(
                    "outlined type=date stack-label"
                )
                end = ui.input("Data di fine *").props("outlined type=date stack-label")
            note(
                "Le date non possono sovrapporsi a un tuo viaggio pianificato o in corso. Sarai automaticamente tra i partecipanti."
            )

            async def save() -> None:
                if not name.value.strip() or not start.value or not end.value:
                    raise ApiError("Inserisci nome e date del viaggio.")
                if end.value < start.value:
                    raise ApiError("La data di fine precede quella di inizio.")
                trip = await request(
                    "POST",
                    "trips",
                    session,
                    {
                        "name": name.value.strip(),
                        "description": description.value.strip() or None,
                        "start_date": start.value,
                        "end_date": end.value,
                    },
                )
                ui.navigate.to(f"/viaggio/{trip['id']}")

            action("Crea viaggio", save)
        link("Torna ai viaggi", "/viaggi", "text-link")


async def join(session: Session) -> None:
    with shell("trips", "I miei viaggi / Partecipa"):
        heading("Ti hanno dato un codice?")
        text("È un invito. Le conseguenze non sono incluse.", "muted")
        with ui.element("section").classes("panel form-panel") as panel:
            code = ui.input("Codice invito *").props("outlined").classes("w-full")
            note("Puoi richiedere accesso solo a un viaggio pianificato.")

            async def send() -> None:
                if not code.value.strip():
                    raise ApiError("Inserisci il codice ricevuto.")
                await request(
                    "POST",
                    "join-requests",
                    session,
                    {"invitation_code": code.value.strip()},
                )
                panel.clear()
                with panel:
                    heading("Richiesta inviata.", 2)
                    note(
                        "Il viaggio apparirà tra i tuoi viaggi dopo l’approvazione.",
                        "schedule",
                    )

            action("Richiedi accesso", send)
        link("Torna ai viaggi", "/viaggi", "text-link")


def register() -> None:
    @ui.page("/viaggi", response_timeout=12)
    async def trips():
        return await protected(collection)

    @ui.page("/archivio", response_timeout=12)
    async def archive():
        return await protected(lambda session: collection(session, archived=True))

    @ui.page("/viaggi/nuovo")
    async def create():
        return await protected(new_trip)

    @ui.page("/partecipa")
    async def participate():
        return await protected(join)
