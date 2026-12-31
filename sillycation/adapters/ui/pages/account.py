"""Account registration and server-side login."""

from fastapi.responses import RedirectResponse
from nicegui import ui

from sillycation.adapters.ui.actions import action
from sillycation.adapters.ui.client import ApiError, current, login, request
from sillycation.adapters.ui.components import heading, link, note, text
from sillycation.adapters.ui.layout import shell


def access(
    signup: bool, expired: bool = False, registered: bool = False
) -> RedirectResponse | None:
    if current():
        return RedirectResponse("/viaggi")
    with shell("", "Iscrizione" if signup else "Accesso"):
        with ui.element("div").classes("auth-layout"):
            with ui.element("div").classes("auth-poster lime"):
                text("BENVENUTI NEL CLUB.", "eyebrow mono")
                text("Le belle vacanze\nfiniscono.\nLe figuracce no.", "poster-heading")
                ui.image("/assets/holiday.svg").props(
                    'alt="Mascotte-scontrino in vacanza"'
                )
            with ui.element("section").classes("panel auth-form"):
                heading("Entra nella compagnia." if signup else "Bentornato, complice.")
                if expired:
                    note("La sessione è scaduta. Accedi di nuovo.")
                elif registered:
                    note("Account creato. Ora puoi accedere.")
                username = (
                    ui.input("Username")
                    .props("outlined autocomplete=username")
                    .classes("w-full")
                )
                if signup:
                    email = (
                        ui.input("Email")
                        .props("outlined type=email autocomplete=email")
                        .classes("w-full")
                    )
                password = (
                    ui.input("Password", password=True, password_toggle_button=True)
                    .props(
                        "outlined autocomplete="
                        + ("new-password" if signup else "current-password")
                    )
                    .classes("w-full")
                )

                async def submit() -> None:
                    name = username.value.strip()
                    if not name or not password.value.strip():
                        raise ApiError("Inserisci username e password.")
                    if signup:
                        address = email.value.strip()
                        if (
                            address.count("@") != 1
                            or not all(address.split("@"))
                            or " " in address
                        ):
                            raise ApiError("Inserisci un indirizzo email valido.")
                        await request(
                            "POST",
                            "users",
                            body={
                                "username": name,
                                "email": address,
                                "password": password.value,
                            },
                        )
                        password.set_value("")
                        ui.navigate.to("/accesso?registrato=true")
                    else:
                        await login(name, password.value)
                        password.set_value("")
                        ui.navigate.to("/viaggi")

                button = action("Crea account" if signup else "Accedi", submit)
                password.on("keydown.enter", lambda: button.run_method("click"))
                link(
                    "Hai già un account? Accesso"
                    if signup
                    else "Nuovo qui? Iscrizione",
                    "/accesso" if signup else "/iscrizione",
                    "text-link",
                )
    return None


def register() -> None:
    @ui.page("/")
    def index():
        return RedirectResponse("/viaggi" if current() else "/accesso")

    @ui.page("/accesso")
    def sign_in(scaduta: bool = False, registrato: bool = False):
        return access(False, scaduta, registrato)

    @ui.page("/iscrizione")
    def sign_up():
        return access(True)
