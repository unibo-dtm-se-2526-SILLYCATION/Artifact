"""Trip dashboard and creator-only lifecycle controls."""

from nicegui import ui

from sillycation.adapters.ui.actions import action
from sillycation.adapters.ui.client import Session, request
from sillycation.adapters.ui.components import (
    avatar,
    badge,
    heading,
    link,
    note,
    ranking,
    receipt,
    text,
)
from sillycation.adapters.ui.models import Dashboard
from sillycation.adapters.ui.navigation import trip_page

BLOCKS = {
    "before_start": "Aspetta la data di inizio per partire.",
    "missing_participants": "Per partire servono almeno due partecipanti.",
    "before_end": "Potrai concludere il viaggio dalla data di fine.",
    "unresolved_episodes": "Prima di chiudere, tutti devono sistemare le bozze e completare le votazioni.",
}


def lifecycle(session: Session, data: Dashboard) -> None:
    trip = data.trip
    if not data.creator or trip.status == "ARCHIVED":
        return
    endpoint, label, warning = {
        "PLANNED": (
            "activate",
            "Avvia viaggio",
            "Il gruppo verrà chiuso. Non potrai più approvare richieste.",
        ),
        "ACTIVE": (
            "complete",
            "Concludi viaggio",
            "La classifica diventerà definitiva e il viaggio sarà in sola lettura.",
        ),
        "COMPLETED": (
            "archive",
            "Archivia viaggio",
            "Il viaggio verrà spostato nell’archivio di tutti i partecipanti.",
        ),
    }[trip.status]

    async def change() -> None:
        await request("POST", f"trips/{trip.id}/{endpoint}", session)
        ui.navigate.to("/archivio" if endpoint == "archive" else trip.url)

    with ui.element("div").classes("inline-row"):
        button = action(label, change, "secondary", confirmation=warning)
        if data.transition_block:
            button.disable()
            note(BLOCKS[data.transition_block], "lock_outline")


def register_book(data: Dashboard) -> None:
    episodes = sorted(data.episodes, key=lambda e: e.date, reverse=True)
    shared = [e for e in episodes if e.status != "DRAFT"]
    voting = [e for e in shared if e.id in data.voting and data.voting[e.id].can_vote]
    drafts = [e for e in episodes if e.status == "DRAFT"]
    with ui.element("div").classes("section-heading"):
        with ui.element("div"):
            heading("Il registro delle stupidaggini", 2)
            text("Le prove ci sono. Purtroppo anche i testimoni.", "muted")
        if not data.closed:
            link("Nuovo episodio", data.trip.url + "/episodio/nuovo", "button primary")
    groups = [("Condivisi", shared, "Ancora nessuno scontrino condiviso.")]
    if not data.closed:
        groups.extend(
            [
                ("Da votare", voting, "Nessun voto in sospeso."),
                ("Le mie bozze", drafts, "Non hai bozze private."),
            ]
        )
    with ui.tabs().classes("silly-tabs") as tabs:
        labels = [ui.tab(f"{label} · {len(items)}") for label, items, _ in groups]
    with ui.tab_panels(tabs, value=labels[0]).classes("silly-panels"):
        for tab, (_, items, empty) in zip(labels, groups):
            with ui.tab_panel(tab):
                if not items:
                    note(empty, "receipt_long")
                with ui.element("div").classes("receipt-grid"):
                    for episode in items:
                        receipt(data, episode)


def overview(session: Session, data: Dashboard) -> None:
    trip = data.trip
    company = trip.url + "/compagnia"
    with ui.element("section").classes("hero"):
        with ui.element("div").classes("hero-copy"):
            with ui.element("div").classes("inline-row"):
                badge(trip.status)
                text(trip.dates, "mono meta")
            heading(trip.name)
            if trip.description:
                text(trip.description, "hero-description")
            with ui.element("div").classes("hero-bottom"):
                with ui.element("div").classes("avatar-stack"):
                    for person in data.participants[:6]:
                        avatar(data.name(person.user_id))
                link(f"Compagnia · {len(data.participants)}", company, "text-link")
        with ui.element("div").classes("hero-art"):
            ui.image("/assets/holiday.svg").props('alt="Mascotte-scontrino in vacanza"')
            text(
                "VACANZA POCO INTELLIGENTE\nEDIZIONE MOLTO MEMORABILE",
                "hero-stamp mono",
            )
    if trip.status == "PLANNED":
        note("Le votazioni e gli episodi si aprono quando parte il viaggio.")
        if data.creator:
            link(f"Inviti e richieste · {len(data.pending)}", company, "button primary")
    if data.closed:
        note("Viaggio in sola lettura. Il conto è definitivo.", "lock_outline")
    lifecycle(session, data)
    with ui.element("div").classes("overview-grid"):
        with ui.element("section").classes("episodes-section"):
            if trip.status == "PLANNED":
                heading("La compagnia prende forma.", 2)
                for person in data.participants:
                    text(data.name(person.user_id), "person-line")
            else:
                register_book(data)
        with ui.element("aside").classes("overview-aside"):
            with ui.element("div").classes("panel ranking-panel"):
                text(
                    "CLASSIFICA FINALE" if data.closed else "IL CONTO, FINORA",
                    "eyebrow mono",
                )
                heading("Gloria discutibile.", 2)
                text("Più punti, meno buon senso.", "muted")
                ranking(data)
                link("La classifica completa", trip.url + "/classifica")
            with ui.element("div").classes("callout lime"):
                ui.icon("receipt_long")
                heading("Conserva lo scontrino.", 3)
                text("I ricordi sbiadiscono. Le figuracce meritano un archivio.")
                link("Come funziona", "/guida", "text-link")


def register() -> None:
    trip_page("", "trip", overview)
