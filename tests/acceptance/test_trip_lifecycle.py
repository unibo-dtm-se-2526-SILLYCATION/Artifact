"""FR-08 and FR-19 through the public app with a controlled business date."""

from datetime import date, timedelta

from sillycation.adapters.api.dependencies import get_current_date
from tests.integration.api.test_persistent_trip_workflow import (
    JOIN,
    TRIPS,
    credentials,
    request_join,
)


def test_lifecycle_guards_and_locked_membership(open_client) -> None:
    start = date(2030, 5, 1)
    end = start + timedelta(days=2)
    today = start
    with open_client() as client:
        client.app.dependency_overrides[get_current_date] = lambda: today
        owner_id, owner = credentials(client, "owner")
        member_id, member = credentials(client, "member")
        _, waiting = credentials(client, "waiting")
        _, outsider = credentials(client, "outsider")
        created = client.post(
            TRIPS,
            headers=owner,
            json={
                "name": "Bologna",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
            },
        )
        assert created.status_code == 201
        trip = created.json()
        assert trip["status"] == "PLANNED"
        path = f"{TRIPS}/{trip['id']}"
        invitation = client.get(f"{path}/invitation-code", headers=owner)
        assert invitation.status_code == 200
        code = invitation.json()["invitation_code"]

        def rejected(action, state, actor=owner, expected=409):
            # A client-supplied date must never advance the business clock.
            result = client.post(
                f"{path}/{action}", headers=actor, params={"current_date": "2099-01-01"}
            )
            assert result.status_code == expected
            listing = client.get(TRIPS, headers=owner)
            assert listing.status_code == 200
            assert [(row["id"], row["status"]) for row in listing.json()] == [
                (trip["id"], state)
            ]

        rejected("activate", "PLANNED")
        rejected("complete", "PLANNED")
        rejected("archive", "PLANNED")
        approved = request_join(client, member, code)
        pending = request_join(client, waiting, code)
        decision = client.post(
            f"{path}/join-requests/{approved['id']}/approve", headers=owner
        )
        assert decision.status_code == 200
        assert decision.json()["status"] == "APPROVED"
        rejected("activate", "PLANNED", member, 403)
        rejected("activate", "PLANNED", outsider, 403)
        today = start - timedelta(days=1)
        rejected("activate", "PLANNED")
        today = start
        activation = client.post(f"{path}/activate", headers=owner)
        assert activation.status_code == 200
        assert activation.json()["status"] == "ACTIVE"
        rejected("activate", "ACTIVE")
        rejected("archive", "ACTIVE")
        rejected("complete", "ACTIVE")
        assert (
            client.post(
                JOIN, headers=outsider, json={"invitation_code": code}
            ).status_code
            == 409
        )
        for action in ("approve", "reject"):
            rejected(f"join-requests/{pending['id']}/{action}", "ACTIVE")
        queue = client.get(f"{path}/join-requests", headers=owner)
        assert queue.status_code == 200
        assert queue.json() == [pending]

        today = end
        rejected("complete", "ACTIVE", member, 403)
        completed = client.post(f"{path}/complete", headers=owner)
        assert completed.status_code == 200
        assert completed.json()["status"] == "COMPLETED"
        rejected("complete", "COMPLETED")
        rejected("activate", "COMPLETED")

    with open_client() as restarted:
        participants = restarted.get(f"{path}/participants", headers=member)
        assert participants.status_code == 200
        assert sorted(row["user_id"] for row in participants.json()) == sorted(
            [owner_id, member_id]
        )
        listing = restarted.get(TRIPS, headers=member)
        assert listing.status_code == 200
        assert [(row["id"], row["status"]) for row in listing.json()] == [
            (trip["id"], "COMPLETED")
        ]
