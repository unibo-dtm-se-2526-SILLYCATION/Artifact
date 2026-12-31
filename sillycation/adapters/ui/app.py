"""Composition root for the NiceGUI application."""

import os
import secrets
from hashlib import sha256
from pathlib import Path

from nicegui import app, ui

from sillycation.adapters.ui.pages import (
    account,
    episode,
    guide,
    overview,
    people,
    trips,
)

ASSETS = Path(__file__).parent / "assets"


def configure() -> None:
    """Register local assets and visual pages, without importing the backend."""
    app.add_static_files("/assets", ASSETS)
    # A content version prevents stale styles after a CSS change.
    style_version = sha256((ASSETS / "style.css").read_bytes()).hexdigest()[:12]
    ui.add_head_html(
        f'<link rel="stylesheet" href="/assets/style.css?v={style_version}">',
        shared=True,
    )
    for module in (trips, overview, episode, people, account, guide):
        module.register()


def run() -> None:
    configure()
    ui.run(
        title="Sillycation · cattive idee, bei ricordi",
        host=os.getenv("SILLYCATION_UI_HOST", "127.0.0.1"),
        port=int(os.getenv("SILLYCATION_UI_PORT", "8080")),
        storage_secret=secrets.token_urlsafe(32),
        session_middleware_kwargs={"session_cookie": "sillycation", "same_site": "lax"},
        reload=False,
        show=False,
        language="it",
        favicon=ASSETS / "mascot.svg",
    )
