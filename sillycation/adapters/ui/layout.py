"""Responsive application shell shared by all pages."""

from collections.abc import Iterator
from contextlib import contextmanager

from nicegui import ui

from sillycation.adapters.ui.client import current, logout
from sillycation.adapters.ui.components import link, text

NAV = (
    ("I miei viaggi", "/viaggi", "luggage", "trips"),
    ("Il viaggio", "/", "beach_access", "trip"),
    ("Classifica", "/classifica", "emoji_events", "ranking"),
    ("La compagnia", "/compagnia", "people_outline", "people"),
    ("Archivio", "/archivio", "inventory_2", "archive"),
)


@contextmanager
def shell(active: str, breadcrumb: str, trip_url: str = "") -> Iterator[None]:
    session = current()
    ui.colors(primary="#20221F", secondary="#3155D9", accent="#D6F55A")
    link("Salta al contenuto", "#contenuto", "skip-link")
    with ui.element("aside").classes("sidebar"):
        with ui.link(target="/viaggi").classes("brand"):
            ui.image("/assets/mascot.svg").classes("brand-mark").props('alt=""')
            text("sillycation", "wordmark")
        text("CATTIVE IDEE, BEI RICORDI.", "brand-caption mono")
        with (
            ui.element("nav")
            .props('aria-label="Navigazione principale"')
            .classes("main-nav")
        ):
            for label, target, icon, key in NAV:
                if not session:
                    continue
                if key in {"trip", "people", "ranking"}:
                    if not trip_url:
                        continue
                    target = trip_url if key == "trip" else trip_url + target
                with ui.link(target=target).classes(
                    "nav-link selected" if active == key else "nav-link"
                ) as item:
                    if active == key:
                        item.props('aria-current="page"')
                    ui.icon(icon).props('aria-hidden="true"')
                    text(label)
        with ui.element("div").classes("sidebar-bottom"):
            with ui.element("div").classes("sidebar-note"):
                text("Quello che succede\nin vacanza…", "serif")
                text("finisce sullo scontrino.", "muted")
                ui.image("/assets/mascot.svg").props('alt=""').classes("note-mascot")
            link("Guida allo scompiglio", "/guida", "nav-link")
    with ui.element("div").classes("workspace"):
        with ui.element("header").classes("topbar"):
            text(breadcrumb, "breadcrumb")
            with ui.element("div").classes("topbar-actions"):
                if session:

                    def sign_out() -> None:
                        logout(session)
                        ui.navigate.to("/accesso")

                    text(session.username, "strong account-name")
                    ui.button("Esci", icon="logout", on_click=sign_out).props(
                        "flat no-caps dense"
                    )
                else:
                    link("Accesso", "/accesso", "meta text-link")
        with ui.element("main").props('id="contenuto"').classes("main-content"):
            yield
        with ui.element("footer").classes("footer"):
            text(
                "Sillycation © 2026 · Nessuna buona idea è stata maltrattata.",
                "meta muted",
            )
            with ui.element("div").classes("inline-row footer-links"):
                link("Guida", "/guida", "meta text-link")
