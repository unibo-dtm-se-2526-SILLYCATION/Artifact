# Sillycation · integrated frontend verification

## Two-user walkthrough

1. Register and sign in with two different browser profiles or use a private window for the second account. Tabs in the same profile share a session.
2. Create a trip starting and ending today. Open **La compagnia** and share the invitation code with the second user.
3. The second user selects **Ho un codice** and sends a request. The creator refreshes the requests, approves the user and starts the trip.
4. Save an episode as a private draft, review the receipt and select **Invia al gruppo**. Each participant except the protagonist votes once. The last required vote completes the receipt.
5. Refresh the dashboard to see changes by other participants. Resolve outstanding votes and drafts. The creator can complete the trip on or after its end date and archive it. Members retain read access in **Archivio**.

The UI stores bearer tokens in process memory, keyed by signed browser sessions. Use one UI process. The API sees the UI server as a single peer for login throttling.

## Integration results on master revision d2dc33f

The Windows Python 3.11 run passed all 1,264 tests in 203.37 seconds. Starlette issued one AnyIO deprecation warning. Statement coverage measured with `poetry run coverage run --source=sillycation -m pytest -q` and `poetry run coverage report --precision=2` reached 96.28% for the package, 97.07% for the API adapter and 93.93% for the UI adapter. CI retains its own application and overall thresholds. Ruff, formatting, Mypy, wheel and sdist builds passed.

The authenticated dashboard preserves the shared domain’s exact fractional ranking calculations. The API converts scores to decimal values for transport. The frontend displays those values and uses the positions supplied by the backend.

With the optional Compose file, both services became healthy on isolated host ports 18000 and 18080. The frontend container reached the backend OpenAPI dashboard contract and received HTTP 401 for an anonymous trip request. The browser-facing service redirected anonymous visits to the sign-in page and served all three local assets. The two-user workflow ran in the NiceGUI simulator against FastAPI and temporary SQLite. The Compose checks predate the guide module rename. After cleanup, browser checks confirmed that the guide uses three columns at 1280 px and one at 390 px. The link to sign-in worked and both pages fit both widths without horizontal document scrolling.

These results apply to the local checkout. CI execution and Renovate activation require remote verification. [Publication is suspended](ci.md#publication-pause). The checks exclude optional extensions FR-22–24.

## Workflows and responsibilities

| Requirements | Screens | Verification |
| --- | --- | --- |
| FR-01–02 | Sign-in, registration and sign-out | The JWT stays in the NiceGUI process. Actions from expired sessions stop before execution. |
| FR-03–08 | Trips, trip creation, joining by code and group membership | A request alone grants no access. Only the organizer sees the code and approval queue. |
| FR-09–12 | Register, editor and details | Drafts are private. Submission requires confirmation and opens voting. |
| FR-13–16 | Receipt and voting | Users choose from 1 to 5 with no default selection. The response indicates voting eligibility and outstanding votes without disclosing individual choices. |
| FR-17–18 | Ranking | The GUI displays the position and total returned by the API. Amounts are symbolic and appear with up to two decimal places. |
| FR-19–21 | Dashboard and archive | The server identifies what prevents completion, including other users’ drafts. Their content stays private. Archived trips are read-only. |

The trip page loads `GET /api/v1/trips/{trip_id}/dashboard`. The server verifies membership before reading episodes and retrieves names in one query for all authorized identifiers. The dashboard shares activation and completion rules with the domain commands. The server rechecks permissions on every write, even if the user opened the page before a state change.

## Reproducible checks

The table links each requirement to a use case and a test. File paths are relative to `tests/`. HTTP paths use the prefix `/api/v1`.

| FR | Use case or rule | Scenario verified | Test |
| --- | --- | --- | --- |
| 01 | RegisterUser | POST /users with valid and duplicate data | unit/test_user_use_cases.py |
| 02 | AuthenticateUser | POST /auth/login and rejection of invalid credentials | integration/api/test_http_authentication.py |
| 03 | CreateTrip | Creation with valid dates and overlap checks | unit/test_trip_use_cases.py |
| 04 | GetTripInvitationCode | Only the creator can read the invitation code | integration/api/test_persistent_trip_workflow.py |
| 05 | RequestJoinTrip | Access denied pending approval | integration/test_frontend.py |
| 06 | ApproveJoinRequest, RejectJoinRequest | Creator approves or rejects requests | integration/api/test_persistent_trip_workflow.py |
| 07 | GetTripParticipants | Members can view participants | integration/api/test_trip_reads.py |
| 08 | ActivateTrip | Activation on an eligible date with at least two participants | unit/test_trip.py |
| 09 | CreateEpisode | New draft during an active trip | integration/test_frontend.py |
| 10 | EditEpisode, DeleteEpisode | PUT and DELETE for private drafts | integration/api/test_persistent_episode_workflow.py |
| 11 | SubmitEpisode | Irreversible submission to the group | unit/test_episode_use_cases.py |
| 12 | Episode.submit | Voting opens automatically | integration/api/test_persistent_episode_workflow.py |
| 13 | CastVote | Integer vote from 1 to 5 and rejection of duplicates | unit/test_voting_use_cases.py |
| 14 | Episode.cast_vote | Protagonist excluded from voting | unit/test_voting.py |
| 15 | Episode.cast_vote | Voting closes with the last eligible vote | integration/test_frontend.py |
| 16 | Episode.score | Mean available only after voting closes | integration/api/test_persistent_episode_workflow.py |
| 17 | GetParticipantRanking | Sum of completed episode scores per protagonist | unit/test_ranking_service.py |
| 18 | RankingService.calculate | Tied positions with the next position skipped | unit/test_ranking_service.py |
| 19 | CompleteTrip | End date reached with no drafts or open votes | unit/test_trip_use_cases.py |
| 20 | ArchiveTrip, ListMyTrips | Archived trip removed from the current list | integration/api/test_persistent_trip_workflow.py |
| 21 | GetTripDashboard | Members can access the dashboard without seeing others’ drafts | integration/api/test_trip_reads.py |

For NFR-01–03, integration tests check the REST contract, restart with a SQLite file and authorization. For NFR-04–06, the README covers coverage commands, CI configuration and the separation of domain, use cases and adapters. The local checks below address NFR-07–08. The README provides two reproducible setup procedures for NFR-09.

With the Poetry environment installed, run the following command from the Artifact root directory.

```sh
poetry run pytest tests/integration/test_frontend.py tests/integration/api
```

Frontend tests use the NiceGUI simulator and HTTPX with ASGI transport to FastAPI and temporary SQLite storage. They cover account creation, sign-in, sign-out, session expiration, trip creation, invitations, approval, activation, editing and submitting a draft, voting, completion and archiving. HTTP tests also verify forbidden requests, privacy, draft deletion and persistence across restarts.

## Earlier browser checks and local performance

Checks in the integrated browser used separate test data. At 1280 px they covered sign-in, the trip list, the register and trip completion. At 390 × 844 px they covered the **Da votare** filter, receipt details, vote selection, confirmation and score display. The vote button remained disabled until selection. The final vote enabled trip completion. None of the pages checked required horizontal document scrolling.

Measurements used Windows, Python 3.11, local Uvicorn, a temporary SQLite file, synchronous HTTPX with connection reuse, sequential requests and two participants. Client-side timings include loopback transfer.

| Operation | Sample | Measured time |
| --- | --- | --- |
| Registration and sign-in | Two accounts | 142.5–286.8 ms |
| Trip creation, invitation, approval and activation | One trip | 12.4–34.0 ms |
| Creation, editing, deletion, submission and voting | Three drafts, one deleted | 19.1–27.1 ms |
| Dashboard with ranking, one completed episode and one open for voting | 20 reads | Median 15.2 ms, maximum 21.4 ms |

This sample checks the local NFR-07 workflow for a small group. It does not measure concurrent loads or remote deployments. To reproduce it, follow the two-user walkthrough, time each response with a monotonic clock and repeat the read before the final vote.
