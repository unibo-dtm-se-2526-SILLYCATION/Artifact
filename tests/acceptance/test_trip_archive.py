"""FR-19 and FR-20: preserve a played trip across closure and restart."""

import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from tests.integration.api.test_persistent_episode_workflow import (
    active_trip,
    assert_final_results,
    draft,
)
from tests.integration.api.test_persistent_trip_workflow import JOIN, TRIPS, credentials


def stored_votes(database: Path):
    # Ballots are intentionally absent from public responses. Inspect only this
    # scenario's temporary file, read-only, including vote identities.
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute(
            "SELECT id, episode_id, voter_id, value FROM votes ORDER BY id"
        ).fetchall()


def read(client, path, headers):
    result = client.get(path, headers=headers)
    assert result.status_code == 200
    return result.json()


def test_populated_trip_remains_read_only_after_archival_and_restart(
    open_client, tmp_path: Path
) -> None:
    database = tmp_path / "trips.db"
    with open_client() as client:
        trip, (owner_id, owner), (hero_id, hero), (voter_id, voter) = active_trip(
            client
        )
        _, outsider = credentials(client, "outsider")
        code = read(client, f"{trip}/invitation-code", owner)["invitation_code"]
        body, episode = draft(client, trip, owner, hero_id)
        votes = f"{episode}/votes"

        def cannot_finish(status):
            before = read(client, f"{trip}/episodes", owner)
            assert [row["status"] for row in before] == [status]
            assert client.post(f"{trip}/complete", headers=owner).status_code == 409
            assert read(client, TRIPS, owner)[0]["status"] == "ACTIVE"
            assert read(client, f"{trip}/episodes", owner) == before

        cannot_finish("DRAFT")
        submitted = client.post(f"{episode}/submit", headers=owner)
        assert submitted.status_code == 200
        assert submitted.json()["status"] == "VOTING"
        first = client.post(votes, headers=owner, json={"value": 5})
        assert first.status_code == 201
        assert first.json()["status"] == "VOTING"
        cannot_finish("VOTING")
        last = client.post(votes, headers=voter, json={"value": 4})
        assert last.status_code == 201
        assert last.json()["status"] == "COMPLETED"
        ballots = stored_votes(database)
        assert len(ballots) == 2
        assert {(eid, uid, value) for _, eid, uid, value in ballots} == {
            (last.json()["id"], owner_id, 5),
            (last.json()["id"], voter_id, 4),
        }
        paths = [f"{trip}/{part}" for part in ("episodes", "ranking", "participants")]
        snapshot = [read(client, path, voter) for path in paths]
        completed = client.post(f"{trip}/complete", headers=owner)
        assert completed.status_code == 200
        assert completed.json()["status"] == "COMPLETED"
        expected = [
            (hero_id, Decimal("4.5"), 1),
            *[(uid, Decimal(0), 2) for uid in sorted((owner_id, voter_id))],
        ]
        assert_final_results(client, trip, episode, voter, expected)

        def reject_writes(api):
            for method, path, payload, actor in [
                ("POST", JOIN, {"invitation_code": code}, outsider),
                ("POST", f"{trip}/episodes", body, owner),
                ("PUT", episode, {**body, "title": "Changed"}, owner),
                ("DELETE", episode, None, owner),
                ("POST", f"{episode}/submit", None, owner),
                ("POST", votes, {"value": 1}, voter),
            ]:
                response = api.request(method, path, headers=actor, json=payload)
                assert response.status_code == 409, (method, path, response.status_code)
            assert [read(api, path, voter) for path in paths] == snapshot
            assert stored_votes(database) == ballots

        reject_writes(client)
        assert client.post(f"{trip}/archive", headers=voter).status_code == 403
        assert read(client, TRIPS, owner)[0]["status"] == "COMPLETED"
        archived = client.post(f"{trip}/archive", headers=owner)
        assert archived.status_code == 200
        assert archived.json()["status"] == "ARCHIVED"

    with open_client() as restarted:
        for action in ("activate", "complete", "archive"):
            assert restarted.post(f"{trip}/{action}", headers=owner).status_code == 409
        reject_writes(restarted)
        history = f"{TRIPS}?archived=true"
        for actor in (owner, hero, voter):
            assert read(restarted, TRIPS, actor) == []
            rows = read(restarted, history, actor)
            assert [(row["id"], row["status"]) for row in rows] == [
                (archived.json()["id"], "ARCHIVED")
            ]
            assert [read(restarted, path, actor) for path in paths] == snapshot
        assert read(restarted, history, outsider) == []
        for path in paths:
            assert restarted.get(path, headers=outsider).status_code == 403
