"""Small shared presentation components; no domain decisions or side effects."""

from decimal import Decimal

from nicegui import ui

from sillycation.adapters.ui.models import Dashboard, Episode

STATUS = {
    "ACTIVE": ("In corso", "lime"),
    "PLANNED": ("Pianificato", "lilac"),
    "COMPLETED": ("Concluso", "neutral"),
    "ARCHIVED": ("Archiviato", "neutral"),
    "VOTING": ("In votazione", "lime"),
    "DRAFT": ("Bozza privata", "lilac"),
    "SUBMITTED": ("Inviato", "neutral"),
}


def text(value: str, classes: str = "") -> ui.label:
    return ui.label(value).classes(classes)


def heading(value: str, level: int = 1, classes: str = "") -> None:
    # Native heading elements preserve the document outline for assistive tools.
    with ui.element(f"h{level}").classes(classes):
        ui.label(value)


def badge(status: str) -> None:
    label, color = STATUS[status]
    text(label, f"status {color}")


def link(label: str, target: str, style: str = "button secondary") -> ui.link:
    return ui.link(label, target).classes(style)


def avatar(name: str) -> None:
    colors = ("lilac", "lime", "coral", "blue")
    color = colors[ord(name[0]) % len(colors)]
    text(name[:2].upper(), f"avatar {color}").tooltip(name)


def score(value: Decimal) -> str:
    return format(value, ".2f").rstrip("0").rstrip(".").replace(".", ",")


def note(message: str, icon: str = "info") -> None:
    with ui.element("div").classes("notice"):
        ui.icon(icon).props('aria-hidden="true"')
        text(message)


def receipt(data: Dashboard, episode: Episode, compact: bool = True) -> None:
    """Render a receipt from display data; unknown scores stay absent."""
    artwork = (
        ("lime", "beach_access"),
        ("lilac", "luggage"),
        ("coral", "local_pizza"),
        ("blue", "sailing"),
    )
    color, icon = artwork[ord(episode.id[0]) % len(artwork)]
    progress = data.voting.get(episode.id)
    with ui.element("article").classes(
        "receipt compact" if compact else "receipt full"
    ):
        with ui.element("div").classes("receipt-top"):
            text("SILLYCATION", "mono receipt-brand")
            text(f"N° {episode.id[:8].upper()}", "mono meta")
        text("UFFICIO OGGETTI IMBARAZZANTI", "mono receipt-subtitle")
        with ui.element("div").classes("receipt-illustration " + color):
            ui.icon(icon).props('aria-hidden="true"')
            text("FATTO. PURTROPPO.", "mini-stamp")
        with ui.element("div").classes("receipt-body"):
            badge(episode.status)
            heading(episode.title, 3 if compact else 2)
            if not compact:
                text(episode.description, "description")
            with ui.element("dl").classes("receipt-facts mono"):
                for label, value in (
                    ("Protagonista", data.name(episode.protagonist_id)),
                    ("Data", episode.date.strftime("%d/%m/%Y")),
                ):
                    with ui.element("div"):
                        with ui.element("dt"):
                            text(label)
                        with ui.element("dd"):
                            text(value)
            with ui.element("div").classes("receipt-total"):
                text("INDICE DI\nASSURDITÀ", "mono meta")
                if episode.score is not None:
                    text(score(episode.score) + " / 5", "receipt-score")
                else:
                    text(
                        "Da definire" if episode.status == "VOTING" else "—",
                        "pending-score",
                    )
            if progress:
                text(
                    f"Voti ricevuti · {progress.received} su {progress.expected}",
                    "muted meta",
                )
            else:
                text("Visibile solo a te", "muted meta")
            if compact:
                link(
                    "Apri lo scontrino",
                    f"{data.trip.url}/episodio/{episode.id}",
                    "receipt-link",
                )
            if not compact:
                ui.element("div").classes("barcode").props('aria-hidden="true"')
                text("NON FISCALE. MOLTO PERSONALE.", "mono receipt-subtitle")


def ranking(data: Dashboard) -> None:
    with ui.element("div").classes("ranking-list"):
        for row in data.ranking:
            name = data.name(row.user_id)
            with ui.element("div").classes("ranking-row"):
                text(str(row.position).zfill(2), "rank-number mono")
                avatar(name)
                with ui.element("div").classes("rank-name"):
                    text(
                        name + (" · tu" if row.user_id == data.viewer_id else ""),
                        "strong",
                    )
                text(score(row.score), "rank-score mono")
