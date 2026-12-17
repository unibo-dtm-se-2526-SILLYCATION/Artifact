"""Public FastAPI clients sharing one isolated SQLite file per scenario."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sillycation.adapters.api.app import create_app
from sillycation.adapters.persistence.database import DATABASE_URL_VARIABLE
from tests.integration.api.test_http_authentication import clock as clock


@pytest.fixture
def open_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock):
    monkeypatch.setenv(DATABASE_URL_VARIABLE, f"sqlite:///{tmp_path / 'trips.db'}")

    def start() -> TestClient:
        return TestClient(create_app(auth_clock=clock))

    return start
