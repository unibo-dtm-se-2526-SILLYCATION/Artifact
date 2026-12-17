"""FR-04 through FR-07: invitation, admission and durable membership."""

from tests.integration.api.test_persistent_trip_workflow import (
    JOIN,
    TRIPS,
    create_trip,
    credentials,
    request_join,
)


def participant_ids(client, path, headers) -> list[str]:
    response = client.get(f"{path}/participants", headers=headers)
    assert response.status_code == 200
    return sorted(item["user_id"] for item in response.json())


def test_join_conflicts_on_shared_day_but_allows_next_day(open_client) -> None:
    with open_client() as client:
        _, traveller = credentials(client, "traveller")
        host_id, host = credentials(client, "host")
        existing = client.post(
            TRIPS,
            headers=traveller,
            json={
                "name": "Milan",
                "start_date": "1999-12-29",
                "end_date": "2000-01-01",
            },
        )
        assert existing.status_code == 201
        _, shared, code = create_trip(client, host)
        denied = client.post(JOIN, headers=traveller, json={"invitation_code": code})
        assert denied.status_code == 409
        assert denied.json()["error"]["code"] == "invalid_state"

        following = client.post(
            TRIPS,
            headers=host,
            json={
                "name": "Naples",
                "start_date": "2000-01-02",
                "end_date": "2000-01-04",
            },
        )
        assert following.status_code == 201
        consecutive = f"{TRIPS}/{following.json()['id']}"
        invitation = client.get(f"{consecutive}/invitation-code", headers=host)
        assert invitation.status_code == 200
        pending = request_join(client, traveller, invitation.json()["invitation_code"])

    with open_client() as restarted:
        for path, expected in [(shared, []), (consecutive, [pending])]:
            queue = restarted.get(f"{path}/join-requests", headers=host)
            assert queue.status_code == 200
            assert queue.json() == expected
            assert participant_ids(restarted, path, host) == [host_id]


def test_invites_and_approval_recheck_after_membership_changes(open_client) -> None:
    with open_client() as client:
        first_id, first = credentials(client, "first")
        second_id, second = credentials(client, "second")
        guest_id, guest = credentials(client, "guest")
        trip, a, code_a = create_trip(client, first)
        _, b, code_b = create_trip(client, second)
        assert code_a and code_b and code_a != code_b
        for path, other in [(a, second), (b, first)]:
            assert (
                client.get(f"{path}/invitation-code", headers=other).status_code == 403
            )

        # Both applications are valid until the first approval creates a conflict.
        pending_a = request_join(client, guest, code_a)
        pending_b = request_join(client, guest, code_b)
        assert participant_ids(client, b, second) == [second_id]
        for path, owner, pending, status in [
            (a, first, pending_a, "APPROVED"),
            (b, second, pending_b, "REJECTED"),
        ]:
            decision = client.post(
                f"{path}/join-requests/{pending['id']}/approve", headers=owner
            )
            assert decision.status_code == 200
            assert decision.json() == {**pending, "status": status}
        assert client.get(f"{a}/invitation-code", headers=guest).status_code == 403

    with open_client() as restarted:
        assert participant_ids(restarted, a, guest) == sorted([first_id, guest_id])
        assert participant_ids(restarted, b, second) == [second_id]
        assert restarted.get(f"{b}/participants", headers=guest).status_code == 403
        joined = restarted.get(TRIPS, headers=guest)
        assert joined.status_code == 200
        assert [row["id"] for row in joined.json()] == [trip["id"]]
        for path, owner in [(a, first), (b, second)]:
            queue = restarted.get(f"{path}/join-requests", headers=owner)
            assert queue.status_code == 200
            assert queue.json() == []
