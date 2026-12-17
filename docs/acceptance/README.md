# Acceptance testing

The [traceability matrix](traceability-matrix.md) records the evidence available for all 24 functional requirements. **Acceptance testing remains open.** The [official specification](../requirements_specification_final.md) defines the criteria and takes precedence over these summaries. Sections 2–7 cover the 21 core requirements treated as MVP here. Section 8 identifies three optional extensions.

## Reading the matrix

Find an FR by ID. Its title links to the requirement and its Definition of Done link opens the exact checklist at the audited revision. Each record maps that checklist to domain rules, application classes, API operations or a user workflow, and named tests. Follow each test link to its assertions in the original file. The proposed follow-ups are engineering recommendations, not new requirements.

| Assessment | Count | Interpretation |
| --- | ---: | --- |
| PASS | 17 | Existing assertions and the recorded run support the functional behavior. An acceptance scenario may still need to be recorded or exercised through the public application. |
| PARZIALE | 4 | FR-08, FR-11, FR-20 and FR-21 have specific gaps in the evidence or integration. |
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

## Remaining backend work

These are proposed scenarios. For each rejection, compare persisted state before and after the action.

1. **FR-01–02.** Record the existing registration and login workflows, including negative cases. R2 uses successful authentication as a precondition.
2. **FR-08, FR-19–20.** Attempt invalid lifecycle actions, complete a trip with resolved episodes, archive it and restart. Compare normal and archive lists, episode scores and final ranking. Attempt writes as creator and member.
3. **FR-09–16.** Use two authenticated sessions to check draft privacy and visibility immediately after submission. Check immutable episodes and votes, date boundaries and the last eligible vote with different group sizes.
4. **FR-17–18.** Persist multiple episodes and compare a total of three scores of 10/3 with two scores of 5. Verify positions 1, 1, 3 and repeat after restart.
5. **FR-21.** Agree on the dashboard data contract with Arianna before writing public integration scenarios. Compare membership, statuses and ranking after votes, completion and archival. Check denial for non-members.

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
