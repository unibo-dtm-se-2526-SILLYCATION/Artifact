"""Trip membership, invitations and participant standings."""

from nicegui import ui

from sillycation.adapters.ui.actions import action
from sillycation.adapters.ui.client import Session, request
from sillycation.adapters.ui.components import (
    avatar,
    heading,
    link,
    note,
    ranking,
    text,
)
from sillycation.adapters.ui.layout import shell
from sillycation.adapters.ui.models import Dashboard, JoinRequest
from sillycation.adapters.ui.navigation import dashboard, protected, trip_page


def leaderboard(session: Session, data: Dashboard) -> None:
    text("IL CONTO DELLE CATTIVE IDEE", "eyebrow mono")
    heading("Il podio del poco buon senso.")
    text("Una classifica in cui arrivare primi è una responsabilità.", "muted")
    with ui.element("div").classes("two-column"):
        with ui.element("section").classes("panel leaderboard"):
            with ui.element("div").classes("section-heading"):
                heading(
                    "Classifica finale" if data.closed else "Classifica provvisoria", 2
                )
                text("TOTALE PUNTI", "mono meta")
            ranking(data)
            text("A parità di punti si condivide la posizione.", "meta muted")
        with ui.element("div").classes("callout lime large-callout"):
            ui.image("/assets/mascot.svg").props('alt=""')
            leaders = [data.name(r.user_id) for r in data.ranking if r.position == 1]
            if any(e.status == "COMPLETED" for e in data.episodes):
                text("IN TESTA", "eyebrow mono")
                heading(", ".join(leaders), 2)
            else:
                heading("Ancora tutti innocenti.", 2)
            text("Chi accumula più punti perde. Anche a pari merito.")
    note(
        "Il totale somma gli indici degli episodi conclusi di cui sei protagonista. Può superare 5."
    )
    link("Torna al viaggio", data.trip.url)


def pending_row(session: Session, data: Dashboard, item: JoinRequest) -> None:
    async def decide(decision: str) -> None:
        await request(
            "POST", f"trips/{data.trip.id}/join-requests/{item.id}/{decision}", session
        )
        ui.navigate.to(data.trip.url + "/compagnia")

    with ui.element("div").classes("inline-row"):
        text(data.name(item.user_id), "strong")
        action("Approva", lambda: decide("approve"))
        action("Rifiuta", lambda: decide("reject"), "secondary")


async def company(session: Session, trip_id: str) -> None:
    data = await dashboard(session, trip_id)
    trip = data.trip
    code = None
    if data.creator and trip.status == "PLANNED":
        result = await request("GET", f"trips/{trip.id}/invitation-code", session)
        code = result["invitation_code"]
    with shell("people", trip.name + " / La compagnia", trip.url):
        text("I TESTIMONI DEI FATTI", "eyebrow mono")
        heading("La compagnia. Nessuno escluso.")
        with ui.element("div").classes("two-column"):
            with ui.element("section").classes("panel"):
                heading(f"Partecipanti · {len(data.participants)}", 2)
                for person in data.participants:
                    name = data.name(person.user_id)
                    with ui.element("div").classes("person-row"):
                        avatar(name)
                        with ui.element("div"):
                            text(
                                name
                                + (" · tu" if person.user_id == data.viewer_id else ""),
                                "strong",
                            )
                            text(
                                "Organizzatore"
                                if person.user_id == trip.creator_id
                                else "Partecipante",
                                "muted meta",
                            )
            with ui.element("section").classes("panel"):
                if code:
                    heading("Un invito allo scompiglio.", 2)
                    text("CODICE INVITO", "eyebrow mono")
                    text(code, "invite-code mono")
                    text(
                        "Condividi il codice con gli amici. Approva le richieste prima di partire."
                    )
                    heading(f"In attesa · {len(data.pending)}", 3)
                    for item in data.pending:
                        pending_row(session, data, item)
                    link("Aggiorna richieste", trip.url + "/compagnia", "text-link")
                elif trip.status == "PLANNED":
                    note(
                        "Chi ha creato il viaggio può invitare e approvare i partecipanti."
                    )
                else:
                    note(
                        "Il gruppo è chiuso. Non è più possibile aggiungere partecipanti.",
                        "lock_outline",
                    )
        link("Torna al viaggio", trip.url)


def register() -> None:
    trip_page("/classifica", "ranking", leaderboard)

    @ui.page("/viaggio/{trip_id}/compagnia", response_timeout=20)
    async def members(trip_id: str):
        return await protected(lambda session: company(session, trip_id))
