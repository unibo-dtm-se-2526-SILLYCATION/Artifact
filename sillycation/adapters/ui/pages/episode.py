"""Private drafts and immutable submitted receipts."""

from nicegui import ui

from sillycation.adapters.ui.actions import action
from sillycation.adapters.ui.client import ApiError, Session, request
from sillycation.adapters.ui.components import heading, link, note, receipt, score, text
from sillycation.adapters.ui.layout import shell
from sillycation.adapters.ui.models import Dashboard, Episode
from sillycation.adapters.ui.navigation import dashboard, protected, trip_page


def voting_panel(session: Session, data: Dashboard, episode: Episode) -> None:
    progress = data.voting[episode.id]
    with ui.element("section").classes("panel voting-panel"):
        if not progress.can_vote:
            heading("Ora tocca agli altri.", 2)
            note(
                "Hai già votato."
                if progress.has_voted
                else "Sei protagonista. Il verdetto spetta alla compagnia."
            )
            link("Aggiorna scontrino", f"{data.trip.url}/episodio/{episode.id}")
            return
        text("IL TUO VERDETTO", "eyebrow mono")
        heading("Quanto è stata una stupidaggine?", 2)
        text("Quanto è stata assurda questa esperienza?", "muted")
        choice = ui.radio(
            {
                1: "1 · Ci può stare",
                2: "2 · Potevi evitarlo",
                3: "3 · Bella stupidaggine",
                4: "4 · Ma davvero?",
                5: "5 · Da raccontare ai nipoti",
            }
        ).classes("vote-options")

        async def vote() -> None:
            await request(
                "POST", f"episodes/{episode.id}/votes", session, {"value": choice.value}
            )
            ui.navigate.to(f"{data.trip.url}/episodio/{episode.id}")

        action(
            "Invia voto", vote, confirmation="Il voto è definitivo. Vuoi registrarlo?"
        ).bind_enabled_from(choice, "value", backward=lambda value: value is not None)
        note(
            "La votazione si chiude quando tutti, escluso il protagonista, hanno votato."
        )


def draft_panel(session: Session, data: Dashboard, episode: Episode) -> None:
    async def publish() -> None:
        await request("POST", f"episodes/{episode.id}/submit", session)
        ui.navigate.to(f"{data.trip.url}/episodio/{episode.id}")

    async def remove() -> None:
        await request("DELETE", f"episodes/{episode.id}", session)
        ui.navigate.to(data.trip.url)

    with ui.element("div").classes("panel"):
        heading("Ancora tra noi.", 2)
        text("Solo tu puoi vedere e modificare questa bozza.")
        link("Modifica la bozza", f"{data.trip.url}/episodio/{episode.id}/modifica")
        action(
            "Invia al gruppo",
            publish,
            confirmation="Si aprirà la votazione. Non potrai più modificare o eliminare lo scontrino.",
        )
        action(
            "Elimina bozza",
            remove,
            "secondary",
            confirmation="Questa bozza verrà eliminata definitivamente.",
        )


def detail(session: Session, data: Dashboard, episode: Episode) -> None:
    link("Torna al registro", data.trip.url, "text-link")
    heading("Le prove della figuraccia.")
    text("Una ricevuta da non presentare al commercialista.", "muted")
    with ui.element("div").classes("detail-grid"):
        receipt(data, episode, compact=False)
        with ui.element("div").classes("detail-side"):
            if episode.status == "VOTING" and not data.closed:
                voting_panel(session, data, episode)
            elif episode.status == "DRAFT" and not data.closed:
                draft_panel(session, data, episode)
            elif episode.score is not None:
                with ui.element("div").classes("panel lime"):
                    text("VERDETTO DEFINITIVO", "eyebrow mono")
                    heading("Il danno è certificato.", 2)
                    text(score(episode.score) + " / 5", "big-score")
                    text("Media dei voti · indice di assurdità")
                    text(
                        "Tutti gli aventi diritto hanno votato. Questo episodio contribuisce alla classifica.",
                        "muted",
                    )
                    link("Apri la classifica", data.trip.url + "/classifica")
            with ui.element("div").classes("panel quiet-panel"):
                heading("A verbale", 3)
                text("Raccontato da " + data.name(episode.author_id))
                text("Protagonista · " + data.name(episode.protagonist_id))
                text("Viaggio · " + data.trip.name)


def editor(session: Session, data: Dashboard, draft: Episode | None = None) -> None:
    trip = data.trip
    link("Torna al registro", trip.url, "text-link")
    if trip.status != "ACTIVE" or (draft and draft.status != "DRAFT"):
        note("Puoi scrivere solo bozze private durante un viaggio in corso.")
        return
    heading("Mettiamolo a verbale.")
    text("Poche righe. Abbastanza per non lasciargliela passare.", "muted")
    with ui.element("div").classes("two-column editor-grid"):
        with ui.element("section").classes("panel form-panel"):
            title = (
                ui.input("Titolo dell'episodio *", value=draft.title if draft else "")
                .props("outlined")
                .classes("w-full")
            )
            story = (
                ui.textarea(
                    "Che cosa è successo? *", value=draft.description if draft else ""
                )
                .props("outlined autogrow")
                .classes("w-full")
            )
            protagonist = (
                ui.select(
                    {p.user_id: data.name(p.user_id) for p in data.participants},
                    label="Protagonista *",
                    value=draft.protagonist_id if draft else None,
                )
                .props("outlined")
                .classes("w-full")
            )
            day = (
                ui.input(
                    "Data dell'episodio *",
                    value=draft.date.isoformat() if draft else "",
                )
                .props(
                    f"outlined type=date stack-label min={trip.start_date} max={trip.end_date}"
                )
                .classes("w-full")
            )
            text("Periodo del viaggio · " + trip.dates, "meta muted")

            async def save() -> None:
                if not all(
                    [
                        title.value.strip(),
                        story.value.strip(),
                        protagonist.value,
                        day.value,
                    ]
                ):
                    raise ApiError("Compila tutti i campi della bozza.")
                fields = {
                    "title": title.value.strip(),
                    "description": story.value.strip(),
                    "date": day.value,
                    "protagonist_id": protagonist.value,
                }
                if draft:
                    item = await request("PUT", f"episodes/{draft.id}", session, fields)
                else:
                    item = await request(
                        "POST", f"trips/{trip.id}/episodes", session, fields
                    )
                ui.navigate.to(f"{trip.url}/episodio/{item['id']}")

            action("Salva bozza", save)
        with ui.element("div").classes("editor-help"):
            ui.image("/assets/mascot.svg").props('alt=""').classes("editor-mascot")
            heading("La memoria è selettiva. Lo scontrino no.", 2)
            note(
                "Salva la bozza per rileggerla. Dopo l’invio al gruppo non potrai più modificarla o eliminarla.",
                "receipt_long",
            )


async def existing(session: Session, trip_id: str, episode_id: str, edit: bool) -> None:
    data = await dashboard(session, trip_id)
    episode = data.episode(episode_id)
    with shell("trip", data.trip.name + " / Scontrino", data.trip.url):
        if not episode:
            heading("Scontrino non trovato.")
            link("Torna al registro", data.trip.url)
        elif edit:
            editor(session, data, episode)
        else:
            detail(session, data, episode)


def register() -> None:
    trip_page("/episodio/nuovo", "trip", editor)

    @ui.page("/viaggio/{trip_id}/episodio/{episode_id}", response_timeout=12)
    async def show(trip_id: str, episode_id: str):
        return await protected(
            lambda session: existing(session, trip_id, episode_id, False)
        )

    @ui.page("/viaggio/{trip_id}/episodio/{episode_id}/modifica", response_timeout=12)
    async def edit(trip_id: str, episode_id: str):
        return await protected(
            lambda session: existing(session, trip_id, episode_id, True)
        )
