"""FR-09–16: observe privacy, submission and vote persistence via the public API."""

from decimal import Decimal

import pytest

from tests.integration.api.test_persistent_episode_workflow import draft
from tests.integration.api.test_persistent_trip_workflow import (
    TRIPS,
    TRIP_DAY,
    credentials,
    request_join,
)

END = "2000-01-03"


def active_group(client, size):
    """Use a multi-day trip so both date boundaries can be observed."""
    group = [credentials(client, f"player{i}") for i in range(size)]
    _, creator = group[0]
    created = client.post(
        TRIPS,
        headers=creator,
        json={"name": "Florence", "start_date": TRIP_DAY, "end_date": END},
    )
    assert created.status_code == 201
    trip = f"{TRIPS}/{created.json()['id']}"
    invitation = client.get(f"{trip}/invitation-code", headers=creator)
    assert invitation.status_code == 200
    for _, member in group[1:]:
        pending = request_join(client, member, invitation.json()["invitation_code"])
        approval = client.post(
            f"{trip}/join-requests/{pending['id']}/approve", headers=creator
        )
        assert approval.status_code == 200
        assert approval.json()["status"] == "APPROVED"
    activation = client.post(f"{trip}/activate", headers=creator)
    assert activation.status_code == 200
    assert activation.json()["status"] == "ACTIVE"
    return trip, group


def episodes(client, trip, headers):
    response = client.get(f"{trip}/episodes", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_only_author_can_publish_private_draft_and_visibility_survives_restart(
    open_client,
):
    with open_client() as client:
        trip, group = active_group(client, 3)
        (_, creator), (author_id, author), (hero_id, hero) = group
        _, outsider = credentials(client, "outsider")
        path = f"{trip}/episodes"
        body, episode = draft(client, trip, author, hero_id)
        assert client.post(path, headers=outsider, json=body).status_code == 403
        for day in ("1999-12-31", "2000-01-04"):
            invalid = {**body, "date": day}
            assert client.post(path, headers=author, json=invalid).status_code == 422
            assert client.put(episode, headers=author, json=invalid).status_code == 422
        (original,) = episodes(client, trip, author)
        assert original["author_id"] == author_id
        assert original["date"] == TRIP_DAY
        assert original["status"] == "DRAFT" and original["score"] is None
        edited = {**body, "title": "At the station", "date": END}
        assert client.put(episode, headers=creator, json=edited).status_code == 403
        assert client.delete(episode, headers=creator).status_code == 403
        assert client.post(f"{episode}/submit", headers=creator).status_code == 403
        assert episodes(client, trip, author) == [original]
        update = client.put(episode, headers=author, json=edited)
        assert update.status_code == 200
        expected = {**original, **edited}
        assert update.json() == expected
        _, discarded = draft(client, trip, author, hero_id)
        assert client.delete(discarded, headers=author).status_code == 204

    with open_client() as client:
        assert episodes(client, trip, author) == [expected]
        for reader in (creator, hero):
            assert episodes(client, trip, reader) == []
        submitted = client.post(f"{episode}/submit", headers=author)
        assert submitted.status_code == 200
        published = {**expected, "status": "VOTING"}
        assert submitted.json() == published
        for _, reader in group:
            assert episodes(client, trip, reader) == [published]
        assert client.get(path, headers=outsider).status_code == 403
        assert client.put(episode, headers=author, json=body).status_code == 409
        assert client.delete(episode, headers=author).status_code == 409
        assert client.post(f"{episode}/submit", headers=author).status_code == 409

    with open_client() as restarted:
        for _, reader in group:
            assert episodes(restarted, trip, reader) == [published]
        assert restarted.get(path, headers=outsider).status_code == 403


@pytest.mark.parametrize(
    "author_index,values",
    [(1, (5,)), (0, (2, 3)), (1, (1, 4, 5))],
    ids=["single-voter", "author-is-protagonist", "repeating-mean"],
)
def test_eligible_votes_survive_restart_and_only_last_vote_sets_score(
    open_client, author_index, values
):
    with open_client() as client:
        trip, group = active_group(client, len(values) + 1)
        hero_id, hero = group[0]
        _, author = group[author_index]
        voters = [headers for _, headers in group[1:]]
        _, episode = draft(client, trip, author, hero_id)
        submitted = client.post(f"{episode}/submit", headers=author)
        assert submitted.status_code == 200
        voting = submitted.json()
        assert voting["status"] == "VOTING" and voting["score"] is None
        votes = f"{episode}/votes"
        assert client.post(votes, headers=hero, json={"value": 5}).status_code == 403
        if len(values) == 1:
            # One accidental acceptance would close this episode immediately.
            for invalid in (0, 6, True, False, "3", 3.0, 2.5, None):
                response = client.post(
                    votes, headers=voters[0], json={"value": invalid}
                )
                assert response.status_code == 422
        for voter, value in zip(voters[:-1], values[:-1]):
            response = client.post(votes, headers=voter, json={"value": value})
            assert response.status_code == 201
            assert response.json() == voting

    with open_client() as restarted:
        assert episodes(restarted, trip, hero) == [voting]
        if len(values) > 1:
            duplicate = restarted.post(votes, headers=voters[0], json={"value": 5})
            assert duplicate.status_code == 409
            assert duplicate.json()["error"]["code"] == "duplicate"
            assert (
                restarted.put(votes, headers=voters[0], json={"value": 5}).status_code
                == 405
            )
            assert restarted.delete(votes, headers=voters[0]).status_code == 405
            assert episodes(restarted, trip, hero) == [voting]
        last = restarted.post(votes, headers=voters[-1], json={"value": values[-1]})
        assert last.status_code == 201
        completed = last.json()
        assert completed["status"] == "COMPLETED"
        assert Decimal(completed["score"]) == Decimal(sum(values)) / len(values)
        assert (
            restarted.post(votes, headers=voters[-1], json={"value": 1}).status_code
            == 409
        )

    with open_client() as reopened:
        for _, reader in group:
            assert episodes(reopened, trip, reader) == [completed]
