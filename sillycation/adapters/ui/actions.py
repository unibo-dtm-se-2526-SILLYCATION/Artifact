"""Common feedback and double-click prevention for form submissions."""

from collections.abc import Awaitable, Callable

from nicegui import ui

from sillycation.adapters.ui.client import ApiError, SessionExpired
from sillycation.adapters.ui.components import heading, text


def action(
    label: str,
    callback: Callable[[], Awaitable[None]],
    style: str = "primary",
    *,
    confirmation: str = "",
) -> ui.button:
    async def perform() -> None:
        if not button.enabled:
            return
        button.disable()
        try:
            if confirmation:
                with ui.dialog() as dialog, ui.card().classes("confirmation-card"):
                    heading(label, 2)
                    text(confirmation)
                    with ui.row():
                        ui.button("Annulla", on_click=dialog.close).props(
                            "flat no-caps"
                        )
                        ui.button(
                            "Conferma", on_click=lambda: dialog.submit(True)
                        ).props("no-caps")
                confirmed = await dialog
                dialog.delete()
                if not confirmed:
                    return
            await callback()
        except SessionExpired:
            ui.navigate.to("/accesso?scaduta=true")
        except ApiError as error:
            ui.notify(str(error), type="negative", multi_line=True)
        finally:
            button.enable()

    button = ui.button(label, on_click=perform, color=None)
    return button.props("unelevated no-caps").classes(style)
