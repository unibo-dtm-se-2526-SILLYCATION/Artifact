# Acceptance testing

The [traceability matrix](traceability-matrix.md) records the evidence available for all 24 functional requirements. **Acceptance testing remains open.** The [official specification](../requirements_specification_final.md) defines the criteria and takes precedence over these summaries. Sections 2–7 cover the 21 core requirements treated as MVP here. Section 8 identifies three optional extensions.

## Reading the matrix

Find an FR by ID. Its title links to the requirement and its Definition of Done link opens the exact checklist at the audited revision. Each record maps that checklist to domain rules, application classes, API operations or a user workflow, and named tests. Follow each test link to its assertions in the original file. The proposed follow-ups are engineering recommendations, not new requirements.

| Assessment | Count | Interpretation |
| --- | ---: | --- |
| PASS | 20 | Existing assertions and the recorded run support the functional behavior. An acceptance scenario may still need to be recorded or exercised through the public application. |
| PARZIALE | 1 | FR-21 has specific gaps in the evidence or integration. |
| N/A | 3 | FR-22–24 are optional and outside this MVP. Reassess them if implemented. |

### What was verified

R1 refers to the previous local run of `poetry run pytest -q` on [240533a](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/commit/240533aea67dc8afcb9a6b545684a4a2a203c577) with Python 3.13.7 and the synchronized lock. All 1,242 tests passed in 75.43 seconds with one Starlette/AnyIO deprecation warning. The audit used that result and inspected assertions. The original documentation audit did not rerun tests. The [post-merge workflow](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/actions/runs/50045299752) failed when a macOS job could not acquire a runner. Deployment was skipped.

- **Unit tests** isolate domain rules or application services, often with in-memory repositories. They can exercise transient states that a client cannot create.
- **Integration tests** check boundaries. HTTP integration tests may substitute identities, commands or repositories. SQLite tests exercise persistence. Public API tests use the in-process application and a test database. A schema assertion proves a declared contract, not execution of each operation.
- **Acceptance scenarios** start from a user goal and record preconditions, actions and observable outcomes against the official criteria. Reuse an existing workflow when its assertions cover the scenario. A passing unit test alone cannot establish full acceptance. Public API tests do not demonstrate browser usability.

### R2 trip creation and membership

On 17 December 2026, the local Python 3.13.7 run of `python -m pytest -q tests/acceptance -x` passed **8 cases** against the application at [f9b850a](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/commit/f9b850a1fd0dda894c664ee06e1b2363c182b093) with the [acceptance tests in this revision](../../tests/acceptance/). The base commit predates these tests. The matrix records the observed outcomes by FR.

The [fixture](../../tests/acceptance/conftest.py) opens the public FastAPI app with a controlled authentication clock and a temporary SQLite file per case. Scenarios use real registration, login and bearer tokens except for the deliberate anonymous request. No identity, repository or unit of work is replaced. Restart checks create a fresh app against the same file.

| Scenarios | Cases | Expected outcomes verified |
| --- | ---: | --- |
| [Creation](../../tests/acceptance/test_trip_creation.py) · FR-03 | 6 | Reject each missing date and reversed dates, require authentication and preserve the original trip on overlap in each open state. |
| [Admission](../../tests/acceptance/test_trip_membership.py) · FR-05 | 1 | Reject a shared day and retain a pending application for a consecutive interval. |
| [Two approvals](../../tests/acceptance/test_trip_membership.py) · FR-04, FR-06, FR-07 | 1 | Restrict invitation codes, recheck overlap at approval and retain only the approved membership across restart. |

The complete local run (`python -m pytest -q -x`) passed all 1,250 cases. Both runs emitted one Starlette/AnyIO deprecation warning. Ruff lint and format checks passed, and Mypy reported no issues in 106 files. R2 adds backend evidence only. Browser acceptance and FR-21 remain open.

### R3 trip lifecycle and archive

On 17 December 2026 the local Python 3.13.7 run against [2657dd8](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/commit/2657dd8d59941958d733bd042181c4ae0dab9e1a) plus the two tests in this revision passed 10 acceptance cases (`python -m pytest -q tests/acceptance -x`) and 1,252 total cases (`python -m pytest -q -x`). Each run emitted one Starlette/AnyIO deprecation warning. Ruff lint and formatting checks passed. Mypy reported no issues in 108 files.

The [lifecycle scenario](../../tests/acceptance/test_trip_lifecycle.py) starts with one creator. It isolates the minimum group size from the start-date rule by approving a second participant before trying early activation. Only the backend business date dependency is controlled. A client-supplied future date cannot bypass either date check. The test verifies state after denied actions, including skipped and repeated transitions. A pending request stays pending when decisions are locked. After restart the approved membership is unchanged.

The [archive scenario](../../tests/acceptance/test_trip_archive.py) plays a trip through the public API. Completion fails in DRAFT and during partial voting, then succeeds after the final vote. SUBMITTED remains transient and is covered separately at the application layer. The test compares participants, episodes, scores and ranking before closure, after denied writes and after reopening the archived trip. Individual ballots are private, so a read-only query checks vote IDs, episode IDs, voters and values in the temporary SQLite file. All mutations use authenticated HTTP requests.

The default trip list and `archived=true` history filter satisfy the functional visibility criteria for FR-08 and FR-20 at the API boundary. Browser navigation, disabled controls and the FR-21 dashboard remain unverified.

### R4 episode visibility and voting

On 17 December 2026, Python 3.13.7 ran the application at [11a5690](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/commit/11a56900a0a646c55d148fceec857d6dad9172ad) with the tests in this revision. Local runs of `python -m pytest -q -x` passed all 4 new cases targeting `tests/acceptance/test_episode_voting.py`, all 14 cases targeting `tests/acceptance` and all 1,256 cases without a path. Each run emitted one Starlette/AnyIO deprecation warning. Ruff and formatting passed. Mypy reported no issues in 109 files.

The [public API scenarios](../../tests/acceptance/test_episode_voting.py) reuse the SQLite client fixture, registration, login, join request and draft helpers. Each client restart opens a new app on the same temporary file. The scenarios use distinct bearer tokens and no identity or repository overrides.

- **Publication (FR-09–12).** A participant creates a private draft. Even the trip creator cannot publish it. The author edits it and deletes a second draft. After reopening the app, the author submits the remaining draft. Members see it immediately and again after restart. Attempts to change it fail. Inspection of [Episode.submit at the tested revision](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/11a56900a0a646c55d148fceec857d6dad9172ad/sillycation/domain/episode.py#L211-L221) confirms DRAFT → SUBMITTED → VOTING. Only the final VOTING state is observable in the submission response.
- **Voting (FR-12–16).** Groups of two, three and four exercise one eligible voter, an author who is also the protagonist, and a repeating mean. The tests restart before the last vote and again after completion. Rejected requests cannot replace earlier scores. The public decimal score is checked against the arithmetic mean. Existing domain tests check exact fractions.

FR-11 has functional PASS evidence. Browser verification remains open.

## Remaining backend work

These are proposed scenarios. For each rejection, compare persisted state before and after the action.

1. **FR-01–02.** Record the existing registration and login workflows, including negative cases. R2 uses successful authentication as a precondition.
2. **FR-17–18.** Persist multiple episodes and compare a total of three scores of 10/3 with two scores of 5. Verify positions 1, 1, 3 and repeat after restart.
3. **FR-21.** Agree on the dashboard data contract with Arianna before writing public integration scenarios. Compare membership, statuses and ranking after votes, completion and archival. Check denial for non-members.

## NiceGUI and open decisions

For FR-21 the internal dashboard router has tests, but the public app at R1 returns 404 for `GET /api/v1/trips/{trip_id}/dashboard`. The public API offers `GET /api/v1/trips` and per-trip reads for `participants`, `episodes` and `ranking`. The [response models](../../sillycation/adapters/api/schemas/responses.py) expose IDs for participants and omit the description from the trip summary. Confirm the required display data with Arianna. The specification does not prescribe whether to combine reads or expose an aggregate endpoint.

Once NiceGUI is available, follow NFR-08 on desktop and mobile-sized viewports. Check registration and login feedback, trip creation and joining, creator-only decisions, draft privacy, voting controls, status changes, scores, ties and read-only archive navigation. Confirm that FR-21 shows updated data to another member and excludes outsiders. Record both viewport results separately.

### Specification questions

- **FR-06.** The current overlap decision can return HTTP 200 with a REJECTED request. Check the decision and actual membership. The specification does not mandate a particular HTTP code here.
- **FR-08.** A pending request remains pending after activation and can no longer be decided. The specification leaves its eventual disposition open.
- **FR-11–12.** [Episode.submit](../../sillycation/domain/episode.py) passes through SUBMITTED within one operation. The observable result is VOTING. No manual opening step is assumed.
- **FR-17–18 and FR-24.** With no completed episodes everyone ties at zero. Clarify whether everyone counts as a loser in that case if the extension is selected. INV-23 describes losers even though FR-24 is optional.
- **DISPUTED.** The proposed extension has no FR in this revision. It needs an agreed specification before it can enter this matrix.

## Recording results for the university report

For each scenario, record the FR and checklist items, responsible rule or service, public operation or screen, test node ID or manual steps, initial data and roles, expected outcome, observed outcome, PASS or FAIL, date, exact commit and environment. Include a reproducible command or viewport, a stable link to the run or sanitized evidence, and an issue for any discrepancy. Mark pending scenarios as unexecuted until observed. Keep prior runs identifiable when updating the matrix.

Link the versioned matrix and results from the report's validation section. Explain any scope exclusions and distinguish local, CI and browser results. Before closing acceptance, reconcile every implemented FR with its scenarios and actual outcomes under NFR-04 and section 17. Track NFR checks separately.
