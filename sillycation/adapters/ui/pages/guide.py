"""Product explanation."""

from nicegui import ui

from sillycation.adapters.ui.components import heading, link, note, text
from sillycation.adapters.ui.layout import shell


def guide() -> None:
    with shell("", "Guida allo scompiglio"):
        text("IL REGOLAMENTO DEL POCO BUON SENSO", "eyebrow mono")
        heading("Una vacanza. Tutte le prove.")
        text(
            "Sillycation conserva gli episodi assurdi del viaggio e lascia al gruppo il verdetto.",
            "muted",
        )
        with ui.element("div").classes("trip-grid"):
            for title, description, icon in (
                (
                    "Racconta il fatto.",
                    "Durante il viaggio scrivi una bozza e scegli il protagonista. Dopo l'invio non potrai più modificarla.",
                    "edit_note",
                ),
                (
                    "Misura l'assurdità.",
                    "Un voto intero da 1 a 5, una volta sola. Il protagonista si astiene. Il resto del gruppo decide.",
                    "receipt_long",
                ),
                (
                    "Conserva il ricordo.",
                    "Quando tutti hanno votato, lo scontrino è completo. Il punteggio va al protagonista: chi ne accumula di più perde.",
                    "inventory_2",
                ),
            ):
                with ui.element("section").classes("panel guide-card"):
                    ui.icon(icon).props('aria-hidden="true"')
                    heading(title, 2)
                    text(description)
        note(
            "Non sono recensioni, pagamenti o multe reali. Lo scontrino è il modo di raccontare un ricordo."
        )
        link("Ho capito. Andiamo.", "/", "button primary")


def register() -> None:
    ui.page("/guida")(guide)
