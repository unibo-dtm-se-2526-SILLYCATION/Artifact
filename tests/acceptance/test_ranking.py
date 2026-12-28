"""FR-16–18: equal totals from different episode means survive restart."""

from decimal import Decimal

from tests.acceptance.test_episode_voting import active_group
from tests.integration.api.test_persistent_episode_workflow import draft


def test_repeating_means_tie_integer_scores_after_restart(open_client):
    with open_client() as client:
        trip, group = active_group(client, 4)
        (first, author), (second, _), (third, _), (fourth, reader) = group
        scores = [
            (first, (1, 4, 5)),
            (first, (1, 4, 5)),
            (first, (1, 4, 5)),
            (second, (5, 5, 5)),
            (second, (5, 5, 5)),
            (third, (2, 3, 4)),
        ]
        for hero, values in scores:
            _, episode = draft(client, trip, author, hero)
            assert client.post(f"{episode}/submit", headers=author).status_code == 200
            voters = [headers for user, headers in group if user != hero]
            for voter, value in zip(voters, values, strict=True):
                vote = client.post(
                    f"{episode}/votes", headers=voter, json={"value": value}
                )
                assert vote.status_code == 201
            assert vote.json()["status"] == "COMPLETED"
            assert Decimal(vote.json()["score"]) == Decimal(sum(values)) / 3

        ranking = client.get(f"{trip}/ranking", headers=reader)
        assert ranking.status_code == 200
        rows = ranking.json()
        assert [row["position"] for row in rows] == [1, 1, 3, 4]
        assert {row["user_id"]: Decimal(row["score"]) for row in rows} == {
            first: 10,
            second: 10,
            third: 3,
            fourth: 0,
        }
        assert [Decimal(row["score"]) for row in rows] == [10, 10, 3, 0]

    with open_client() as restarted:
        restored = restarted.get(f"{trip}/ranking", headers=reader)
        assert restored.status_code == 200
        assert restored.json() == rows
