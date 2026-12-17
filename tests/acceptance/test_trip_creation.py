"""FR-03: verify creation failures through the authenticated public API."""

import pytest

from tests.integration.api.test_persistent_trip_workflow import (
    TRIPS,
    create_trip,
    credentials,
    request_join,
)

TRIP = {"name": "Rome", "start_date": "2000-01-01", "end_date": "2000-01-03"}


@pytest.mark.parametrize("invalid", ["missing_start", "missing_end", "inverted"])
def test_invalid_dates_leave_no_trip(open_client, invalid: str) -> None:
    body = TRIP.copy()
    if invalid == "inverted":
        body["end_date"] = "1999-12-31"
    else:
        del body["start_date" if invalid == "missing_start" else "end_date"]

    with open_client() as client:
        _, owner = credentials(client, "owner")
        response = client.post(TRIPS, headers=owner, json=body)
        assert response.status_code == 422

    with open_client() as restarted:
        trips = restarted.get(TRIPS, headers=owner)
        assert trips.status_code == 200
        assert trips.json() == []


def test_anonymous_creation_is_rejected(open_client) -> None:
    with open_client() as client:
        response = client.post(TRIPS, json=TRIP)
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("active", [False, True], ids=["planned", "active"])
def test_creation_rejects_overlap(open_client, active: bool) -> None:
    with open_client() as client:
        _, owner = credentials(client, "owner")
        first, path, code = create_trip(client, owner)
        if active:
            _, guest = credentials(client, "guest")
            pending = request_join(client, guest, code)
            approval = client.post(
                f"{path}/join-requests/{pending['id']}/approve", headers=owner
            )
            assert approval.status_code == 200
            assert approval.json()["status"] == "APPROVED"
            activation = client.post(f"{path}/activate", headers=owner)
            assert activation.status_code == 200
            assert activation.json()["status"] == "ACTIVE"

        conflict = client.post(TRIPS, headers=owner, json=TRIP)
        assert conflict.status_code == 409
        assert conflict.json()["error"]["code"] == "invalid_state"

    with open_client() as restarted:
        trips = restarted.get(TRIPS, headers=owner)
        assert trips.status_code == 200
        assert [(trip["id"], trip["status"]) for trip in trips.json()] == [
            (first["id"], "ACTIVE" if active else "PLANNED")
        ]
