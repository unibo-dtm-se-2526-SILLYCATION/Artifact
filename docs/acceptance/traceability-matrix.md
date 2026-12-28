# Functional requirements and acceptance evidence

[Reading guide and remaining work](README.md) · [Official requirements](../requirements_specification_final.md)

**20 PASS · 1 PARZIALE · 3 N/A.** These are evidence assessments, not final acceptance results.
Each heading and Definition of Done link opens the original wording at the audited revision.
The criteria below summarize the required behavior. The linked tests address the automation clauses.
Rule numbers refer to the [domain invariants and permission matrix](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L1274-L1371).
API paths use the `/api/v1` prefix. Short action suffixes share the preceding resource path.

**Run R1** · [240533a](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/commit/240533aea67dc8afcb9a6b545684a4a2a203c577) · Local full pytest suite, Python 3.13.7, 1,242 passed, one warning.
R1 references the recorded suite outcome and inspected assertions. R1 did not include dedicated acceptance scenarios.

**Run R2** · [Public trip acceptance results](README.md#r2-trip-creation-and-membership) cover FR-03–07. FR-03 moves from PARZIALE to PASS on this evidence. No browser results are claimed.

**Run R3** · [Lifecycle and archive results](README.md#r3-trip-lifecycle-and-archive) add public API evidence for FR-08, FR-19 and FR-20. FR-08 and FR-20 move to functional PASS for the lifecycle and history behavior. NiceGUI navigation and read-only presentation still require browser checks.

**Run R4** · [Episode visibility and voting](README.md#r4-episode-visibility-and-voting) covers FR-09–16. FR-11 moves to functional PASS based on public reads across sessions and restarts, the existing rejection tests and inspection of the transient domain transition.

**Run R5** · [Persistent ranking and ties](README.md#r5-persistent-ranking-and-ties) adds public API evidence for FR-16–18 and reuses the registration and authentication scenarios for FR-01–02.

## [FR-01 — User Registration](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L24) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L40-L50) | Unique username and email, required credentials, protected password and durable API registration. |
| Rules | FR-01 uniqueness and NFR-03 |
| Use cases | [`RegisterUser`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/user_use_cases.py#L10) |
| API | POST /users |
| R1 · 240533a | Registration returns 201, Argon2id hashes survive restart, missing fields return 422 and concurrent duplicates produce one winner. |
| [R5 · PASS](README.md#r5-persistent-ranking-and-ties) | Registration persisted across restart. A duplicate returned 409 and left the original account unchanged. |

- Public API + SQLite · [`test_persistent_registration.py::test_public_registration_persists_exact_password_as_argon2id_across_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_registration.py#L33)
- Public API + SQLite · [`test_persistent_registration.py::test_duplicate_leaves_original_user_unchanged`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_registration.py#L69)
- Public API + SQLite · [`test_persistent_registration.py::test_concurrent_duplicate_has_just_one_winner`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_registration.py#L82)
- HTTP integration · [`test_users.py::test_missing_required_field_returns_validation_error_without_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_users.py#L104)

## [FR-02 — User Authentication](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L54) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L66-L74) | Valid login, rejected bad credentials and authenticated access limited to authorized resources. |
| Rules | §15 permission matrix and NFR-03 |
| Use cases | [`AuthenticateUser`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/user_use_cases.py#L37), [`ListMyTrips`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L83) |
| API | POST /auth/login, GET /trips |
| R1 · 240533a | A real token retrieves only the user's trips. Wrong passwords, unknown users, missing credentials and expired tokens are rejected. |
| [R5 · PASS](README.md#r5-persistent-ranking-and-ties) | A valid login allowed access to the caller’s trips across restart. Missing authentication, wrong passwords and unknown users returned 401. |

- Public API + SQLite · [`test_http_authentication.py::test_real_login_reads_only_own_trips_and_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_http_authentication.py#L68)
- Public API + SQLite · [`test_http_authentication.py::test_bad_password_and_unknown_user_are_uniform`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_http_authentication.py#L127)
- Public API + SQLite · [`test_http_authentication.py::test_signature_algorithm_expiration_and_header`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_http_authentication.py#L195)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_public_openapi_exposes_the_vertical_slice_operations`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L186)

## [FR-03 — Trip Creation](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L78) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L105-L117) | Authenticated creation with mandatory ordered dates, creator membership, PLANNED status, persistence and no overlapping trips. |
| Rules | INV-01–04 |
| Use cases | [`CreateTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L31) |
| API | POST /trips |
| R1 · 240533a | The creator joins automatically. Inverted dates fail and both PLANNED and ACTIVE conflicts prevent saving. Invalid dates and null are tested separately from omission. |
| R2 · PASS | Anonymous creation returned 401. Missing and inverted dates returned 422 with an empty list after restart. Overlaps with PLANNED and ACTIVE trips returned 409 and only the original trip remained. |

- Public acceptance · [`test_invalid_dates_leave_no_trip`](../../tests/acceptance/test_trip_creation.py)
- Public acceptance · [`test_anonymous_creation_is_rejected`](../../tests/acceptance/test_trip_creation.py)
- Public acceptance · [`test_creation_rejects_overlap`](../../tests/acceptance/test_trip_creation.py)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- Application · [`test_trip_use_cases.py::test_create_trip_persists_creator_membership_and_supplied_values`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L154)
- Application · [`test_trip_use_cases.py::test_create_checks_creator_conflicts`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L201)
- HTTP integration · [`test_trip_writes.py::test_gate_blocks_before_use_cases_repositories_and_generators`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L138)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_public_openapi_exposes_the_vertical_slice_operations`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L186)
- HTTP integration · [`test_trip_writes.py::test_domain_rejects_inverted_period_without_saving`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L345)
- HTTP integration · [`test_trip_writes.py::test_create_rejects_invalid_http_input_without_execution`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L289)

## [FR-04 — Trip Invitation Code](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L121) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L133-L142) | Unique generated code, readable by the creator and usable only for a valid planned trip. |
| Rules | FR-04 uniqueness and §10.1 |
| Use cases | [`GetTripInvitationCode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L35), [`RequestJoinTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L65), [`CreateTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L31) |
| API | GET /trips/{trip_id}/invitation-code, POST /join-requests |
| R1 · 240533a | The server supplies a code, rejects reuse, restricts retrieval and refuses malformed, unknown or unavailable codes. |
| R2 · PASS | Two creators obtained distinct codes. Cross-creator reads and an approved member's read returned 403. |

- Public acceptance · [`test_invites_and_approval_recheck_after_membership_changes`](../../tests/acceptance/test_trip_membership.py)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- Application · [`test_trip_use_cases.py::test_create_does_not_reuse_identity_or_invitation`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L216)
- HTTP integration · [`test_trip_writes.py::test_providers_allocate_server_owned_values_and_repository_is_explicit`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L445)
- HTTP integration · [`test_trip_writes.py::test_join_validates_body_without_execution`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L307)
- HTTP integration · [`test_trip_writes.py::test_unknown_invitation_returns_not_found`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L364)
- HTTP integration · [`test_trip_writes.py::test_join_request_is_rejected_after_planned_state`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L498)

## [FR-05 — Join Trip Request](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L146) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L170-L181) | Persist a pending request without membership. Reject duplicates, members, closed admission and overlapping dates while allowing disjoint trips. |
| Rules | INV-04–05 and §10.1 |
| Use cases | [`RequestJoinTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L65) |
| API | POST /join-requests |
| R1 · 240533a | Disjoint dates allow PENDING without membership. Shared endpoints conflict. Duplicate and late requests fail. Both concurrent requests appear in the subsequent API read. |
| R2 · PASS | Sharing the last day returned 409. Starting the following day returned 201. Only the second request was pending after restart and neither granted membership. |

- Public acceptance · [`test_join_conflicts_on_shared_day_but_allows_next_day`](../../tests/acceptance/test_trip_membership.py)
- Application · [`test_trip_use_cases.py::test_request_join_persists_pending_request_without_membership`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L226)
- HTTP integration · [`test_trip_writes.py::test_duplicate_join_request_or_existing_membership_is_rejected`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L480)
- HTTP integration · [`test_trip_writes.py::test_join_request_is_rejected_after_planned_state`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L498)
- HTTP integration · [`test_trip_writes.py::test_join_request_with_overlapping_trip_is_rejected`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L520)
- Domain · [`test_trip_conflict_service.py::test_period_overlap_for_relevant_statuses`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_conflict_service.py#L52)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_concurrent_join_requests_both_survive`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L149)

## [FR-06 — Participant Approval](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L185) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L201-L213) | Only the creator lists and decides pending requests while planned. Recheck conflicts before adding an approved member. Rejection grants no access. |
| Rules | INV-04–05 and §10.1 |
| Use cases | [`GetPendingJoinRequests`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L46), [`ApproveJoinRequest`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L89), [`RejectJoinRequest`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L115) |
| API | GET /trips/{trip_id}/join-requests, POST /trips/{trip_id}/join-requests/{request_id}/approve or /reject |
| R1 · 240533a | Only the approved applicant joins. Concurrent conflicting approvals persist one rejection. Decisions after activation fail. |
| R2 · PASS | Both requests were pending before the first approval. The second approval returned 200 with REJECTED. Both pending queues were empty after restart. |

- Public acceptance · [`test_invites_and_approval_recheck_after_membership_changes`](../../tests/acceptance/test_trip_membership.py)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- HTTP integration · [`test_trip_writes.py::test_only_creator_can_manage_trip_and_query_or_body_cannot_spoof_actor`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L327)
- Application · [`test_trip_use_cases.py::test_approval_rechecks_and_persists_decision`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L302)
- Application · [`test_trip_use_cases.py::test_decisions_delegate_invariants_without_saving`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L330)
- SQLite · [`test_sql_concurrent_commands.py::test_approval_on_overlapping_trip_commits_existing_use_case_rejection`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/test_sql_concurrent_commands.py#L228)
- HTTP integration · [`test_trip_writes.py::test_approval_reports_existing_use_case_rejection_on_new_overlap`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L375)

## [FR-07 — View Trip Participants](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L217) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L227-L235) | Members see persisted participants including the creator. Outsiders cannot read the list. |
| Rules | INV-02 and §15 |
| Use cases | [`GetTripParticipants`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L68) |
| API | GET /trips/{trip_id}/participants |
| R1 · 240533a | The approved member sees exactly the creator and approved member. The rejected applicant is absent and an outsider receives 403. |
| R2 · PASS | After restart the approved guest saw the creator and guest. The other trip retained only its creator and denied the guest access with 403. |

- Public acceptance · [`test_invites_and_approval_recheck_after_membership_changes`](../../tests/acceptance/test_trip_membership.py)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- HTTP integration · [`test_trip_reads.py::test_member_can_read_participants_and_history`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L190)
- HTTP integration · [`test_trip_reads.py::test_non_member_cannot_spoof_identity_to_bypass_use_case_authorization`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L232)

## [FR-08 — Trip Lifecycle Management](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L239) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L289-L302) | Creator-only ordered lifecycle, activation date and minimum group size, frozen membership, closed writes and separate archive history. |
| Rules | INV-05–06 and INV-19–21 |
| Use cases | [`ActivateTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L132), [`CompleteTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L148), [`ArchiveTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L171), [`ListMyTrips`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L83) |
| API | POST /trips/{trip_id}/activate, /complete or /archive and GET /trips?archived=true |
| R1 · 240533a | The public flow reaches all four states. Early or solo activation, invalid closure, late membership and game writes are rejected in separate tests. |
| R3 · PASS | The creator activated on the start date with two members. Early and solo activation, unauthorized actions, invalid transitions and late membership changes failed. State and membership survived rejected actions. The archived trip appeared only in history. |

- Public acceptance · [`test_lifecycle_guards_and_locked_membership`](../../tests/acceptance/test_trip_lifecycle.py)
- Public acceptance · [`test_populated_trip_remains_read_only_after_archival_and_restart`](../../tests/acceptance/test_trip_archive.py)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- Domain · [`test_trip.py::test_activation_before_start_date_is_rejected`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L179)
- Domain · [`test_trip.py::test_activation_requires_at_least_two_participants`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L186)
- Domain · [`test_trip.py::test_active_trip_membership_is_locked`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L208)
- Domain · [`test_trip.py::test_complete_failure_does_not_mutate`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L273)
- Domain · [`test_trip.py::test_archive_rejects_wrong_state_without_mutation`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L309)
- Domain · [`test_join_requests.py::test_requests_cannot_be_created_or_decided_after_activation`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_join_requests.py#L122)
- HTTP integration · [`test_episode_writes.py::test_game_writes_are_rejected_for_non_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L583)

## [FR-09 — Create Episode](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L308) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L335-L347) | An active member creates a valid draft with a stored author, same-trip protagonist and date within the trip. |
| Rules | INV-07–08 and §11 |
| Use cases | [`CreateEpisode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_use_cases.py#L50) |
| API | POST /trips/{trip_id}/episodes |
| R1 · 240533a | The draft retains both identities. Bad fields, out-of-range dates, foreign protagonists, outsiders and inactive trips are rejected. |
| R4 · PASS | A non-creator created a draft on the first day and edited its date to the last day. Dates outside either bound returned 422 on creation and edit. An outsider could not create an episode. |

- Public acceptance · [`test_only_author_can_publish_private_draft_and_visibility_survives_restart`](../../tests/acceptance/test_episode_voting.py)
- Application · [`test_episode_use_cases.py::test_create_persists_draft_using_ports`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode_use_cases.py#L147)
- HTTP integration · [`test_episode_writes.py::test_create_edit_submit_and_vote_workflow_uses_real_domain_rules`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L279)
- HTTP integration · [`test_episode_writes.py::test_episode_body_validation_rejects_bad_and_server_owned_fields`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L417)
- HTTP integration · [`test_episode_writes.py::test_episode_cross_aggregate_validation_is_delegated_to_use_case`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L438)
- HTTP integration · [`test_episode_writes.py::test_outsider_cannot_create_episode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L451)
- HTTP integration · [`test_episode_writes.py::test_game_writes_are_rejected_for_non_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L583)
- SQLite · [`test_sql_episode_repository.py::test_episode_is_saved_and_loaded_in_every_reachable_status`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/test_sql_episode_repository.py#L110)

## [FR-10 — Edit or Delete Draft Episode](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L351) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L363-L373) | Only the author may edit or delete a draft. Revalidate edits and reject changes after submission. |
| Rules | INV-14 and §11 |
| Use cases | [`EditEpisode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_use_cases.py#L83), [`DeleteEpisode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_use_cases.py#L114) |
| API | PUT or DELETE /episodes/{episode_id} |
| R1 · 240533a | The author updates and deletes drafts. Other members receive 403. Invalid edits leave data intact and all three later states reject mutation. |
| R4 · PASS | The trip creator could neither edit nor delete another author's draft. The author's edit and deletion of a separate draft survived restart. After publication even the author received 409 for edit and deletion. |

- Public acceptance · [`test_only_author_can_publish_private_draft_and_visibility_survives_restart`](../../tests/acceptance/test_episode_voting.py)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_public_episode_and_vote_permissions_and_safe_errors`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L104)
- HTTP integration · [`test_episode_writes.py::test_submitted_and_later_episodes_are_immutable`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L383)
- HTTP integration · [`test_episode_writes.py::test_episode_body_validation_rejects_bad_and_server_owned_fields`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L417)
- HTTP integration · [`test_episode_writes.py::test_episode_cross_aggregate_validation_is_delegated_to_use_case`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L438)

## [FR-11 — Submit Episode](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L377) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L397-L408) | Only the author submits a draft on an active trip. It passes through SUBMITTED, becomes visible to members and stays immutable. |
| Rules | INV-14 and §11 |
| Use cases | [`SubmitEpisode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_use_cases.py#L132), [`ListTripEpisodes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_read_use_cases.py#L87) |
| API | POST /episodes/{episode_id}/submit, GET /trips/{trip_id}/episodes |
| R1 · 240533a | Internal reads show the visibility change. The public flow checks draft privacy and returns VOTING. Repeated submission fails. SUBMITTED is transient in the implementation. |
| R4 · PASS | After restart only the author saw the draft. The trip creator could not submit it. All members saw the edited episode immediately after author submission and after another restart. Outsiders received 403. Resubmission returned 409. |

- Public acceptance · [`test_only_author_can_publish_private_draft_and_visibility_survives_restart`](../../tests/acceptance/test_episode_voting.py)
- Domain · [`test_episode.py::test_submission_automatically_opens_voting`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode.py#L148)
- Domain · [`test_episode.py::test_only_author_can_submit`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode.py#L156)
- Domain · [`test_episode.py::test_submission_requires_current_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode.py#L165)
- HTTP integration · [`test_episode_writes.py::test_draft_visibility_changes_only_after_author_submission`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L362)
- HTTP integration · [`test_episode_writes.py::test_submitted_and_later_episodes_are_immutable`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L383)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-12 — Open Episode Voting](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L414) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L432-L440) | Submission automatically opens voting only on active trips for eligible members. Other episode states reject votes. |
| Rules | INV-09–10 and §§11–12 |
| Use cases | [`SubmitEpisode`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_use_cases.py#L132), [`CastVote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/voting_use_cases.py#L11) |
| API | POST /episodes/{episode_id}/submit and /votes |
| R1 · 240533a | Submission reaches VOTING without another call. Draft, submitted and completed episodes reject votes, as do inactive trips and ineligible actors. |
| R4 · PASS | Submission returned VOTING with a null score. Eligible members voted without a separate opening action. |

- Public acceptance · [`test_eligible_votes_survive_restart_and_only_last_vote_sets_score`](../../tests/acceptance/test_episode_voting.py)
- Domain · [`test_episode.py::test_submission_automatically_opens_voting`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode.py#L148)
- HTTP integration · [`test_episode_writes.py::test_votes_are_rejected_outside_voting`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L539)
- HTTP integration · [`test_episode_writes.py::test_game_writes_are_rejected_for_non_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L583)
- HTTP integration · [`test_episode_writes.py::test_protagonist_and_outsider_cannot_vote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L493)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-13 — Vote on Episode](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L444) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L460-L471) | One persistent immutable integer vote from 1 to 5 per eligible participant. Validate direct requests. |
| Rules | INV-09–13 |
| Use cases | [`CastVote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/voting_use_cases.py#L11) |
| API | POST /episodes/{episode_id}/votes |
| R1 · 240533a | All five integers work. Booleans, strings, fractions and out-of-range values fail. Duplicate votes preserve the first value. Stored votes survive reload and only POST is exposed. |
| R4 · PASS | Across the three groups all integers 1–5 were accepted. Out-of-range values, booleans, text, floats and null returned 422. After restart a duplicate returned 409 and PUT/DELETE on the votes collection returned 405. The original values produced the expected mean. |

- Public acceptance · [`test_eligible_votes_survive_restart_and_only_last_vote_sets_score`](../../tests/acceptance/test_episode_voting.py)
- HTTP integration · [`test_episode_writes.py::test_vote_http_input_requires_integer_one_to_five`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L462)
- HTTP integration · [`test_episode_writes.py::test_author_can_cast_every_valid_vote_when_not_protagonist`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L482)
- HTTP integration · [`test_episode_writes.py::test_duplicate_vote_is_rejected_without_changing_previous_value`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L521)
- Domain · [`test_voting.py::test_registered_vote_is_immutable`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_voting.py#L81)
- Domain · [`test_voting.py::test_votes_and_score_cannot_be_modified_externally`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_voting.py#L182)
- SQLite · [`test_sql_episode_repository.py::test_partially_voted_episode_keeps_its_votes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/test_sql_episode_repository.py#L122)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_public_openapi_exposes_the_vertical_slice_operations`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L186)

## [FR-14 — Protagonist Voting Restriction](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L475) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L487-L495) | Exclude the protagonist, allow a different author and other eligible members. |
| Rules | INV-10 and §12 |
| Use cases | [`CastVote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/voting_use_cases.py#L11) |
| API | POST /episodes/{episode_id}/votes |
| R1 · 240533a | A protagonist is refused even when also the author. A different author and a third member both vote successfully. |
| R4 · PASS | The protagonist received 403 even as author. A different author and ordinary eligible members successfully voted. |

- Public acceptance · [`test_eligible_votes_survive_restart_and_only_last_vote_sets_score`](../../tests/acceptance/test_episode_voting.py)
- HTTP integration · [`test_episode_writes.py::test_protagonist_and_outsider_cannot_vote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L493)
- HTTP integration · [`test_episode_writes.py::test_author_who_is_also_protagonist_cannot_vote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L508)
- HTTP integration · [`test_episode_writes.py::test_author_can_cast_every_valid_vote_when_not_protagonist`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L482)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-15 — Automatic Episode Completion](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L499) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L519-L529) | Close automatically after every eligible member votes, never earlier. Reject later votes and calculate the final score across group sizes. |
| Rules | INV-05, INV-10, INV-15 and §12 |
| Use cases | [`CastVote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/voting_use_cases.py#L11) |
| API | POST /episodes/{episode_id}/votes |
| R1 · 240533a | Groups of 2, 3 and 5 close on vote N−1. Late votes leave the score unchanged. Concurrent commits preserve the final result. |
| R4 · PASS | Groups of 2, 3 and 4 stayed in VOTING until vote N−1. The last vote completed the episode and a later attempt returned 409. All participants read the same result after restart. |

- Public acceptance · [`test_eligible_votes_survive_restart_and_only_last_vote_sets_score`](../../tests/acceptance/test_episode_voting.py)
- HTTP integration · [`test_episode_writes.py::test_last_eligible_vote_automatically_completes_different_group_sizes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L552)
- Domain · [`test_voting.py::test_completion_and_mean_after_last_eligible_vote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_voting.py#L149)
- Domain · [`test_voting.py::test_completed_episode_rejects_further_votes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_voting.py#L162)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_vote_commit_rollback_and_concurrent_votes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L143)

## [FR-16 — Episode Score Calculation](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L535) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L552-L560) | Compute the arithmetic mean of valid stored votes and expose a definitive score only after completion. |
| Rules | §14 episode score |
| Use cases | [`CastVote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/voting_use_cases.py#L11), [`ListTripEpisodes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_read_use_cases.py#L87) |
| API | POST /episodes/{episode_id}/votes, GET /trips/{trip_id}/episodes |
| R1 · 240533a | The score is null before completion. Votes 5 and 4 yield 4.5 after reload. A failed commit does not count. |
| R4 · PASS | Partial results had a null score. Final scores matched 5, 2.5 and the decimal representation of 10/3 after restart. Exact fractional arithmetic is separately checked in the domain. |
| [R5 · PASS](../../tests/acceptance/test_ranking.py) | All six final vote responses exposed the expected means of 10/3, 5 or 3. |

- Public acceptance · [`test_eligible_votes_survive_restart_and_only_last_vote_sets_score`](../../tests/acceptance/test_episode_voting.py)
- Domain · [`test_voting.py::test_completion_and_mean_after_last_eligible_vote`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_voting.py#L149)
- SQLite · [`test_sql_episode_repository.py::test_completed_episode_score_is_recomputed_from_stored_votes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/test_sql_episode_repository.py#L155)
- HTTP integration · [`test_episode_writes.py::test_create_edit_submit_and_vote_workflow_uses_real_domain_rules`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L279)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_vote_commit_rollback_and_concurrent_votes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L143)

## [FR-17 — Participant Ranking](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L564) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L586-L596) | Include every participant, sum only completed episodes by protagonist, order by descending total and retain zero scores. |
| Rules | INV-16 and §14 |
| Use cases | [`GetParticipantRanking`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/ranking_use_cases.py#L10) |
| API | GET /trips/{trip_id}/ranking |
| R1 · 240533a | Multiple scores accumulate for the protagonist. Unfinished episodes are ignored, zero totals remain and ordering is checked. |
| [R5 · PASS](README.md#r5-persistent-ranking-and-ties) | Six completed episodes produced totals of 10, 10, 3 and 0 for the four members. The full ranking survived restart. |

- Domain · [`test_ranking_service.py::test_sum_protagonist_scores_descending_and_include_zero`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_ranking_service.py#L72)
- Domain · [`test_ranking_service.py::test_no_completed_episodes_means_all_zero_first_place`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_ranking_service.py#L140)
- Domain · [`test_ranking_service.py::test_non_completed_inconsistent_episodes_are_ignored`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_ranking_service.py#L151)
- HTTP integration · [`test_trip_reads.py::test_ranking_sums_completed_episodes_and_preserves_nontrivial_ties`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L322)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-18 — Ranking Tie Handling](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L600) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L621-L628) | Equal totals share a position, subsequent positions skip ties and input order cannot affect the result. |
| Rules | INV-22 and §14 |
| Use cases | [`GetParticipantRanking`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/ranking_use_cases.py#L10) |
| API | GET /trips/{trip_id}/ranking |
| R1 · 240533a | Permutations preserve positions including 1,2,2,4. Three scores of 10/3 tie two scores of 5 at first place. The next rank is 3. |
| [R5 · PASS](README.md#r5-persistent-ranking-and-ties) | Three means of 10/3 tied two means of 5. Positions were 1, 1, 3, 4 in the same order after restart. |

- Domain · [`test_ranking_service.py::test_ties_and_input_order`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_ranking_service.py#L100)
- Domain · [`test_ranking_service.py::test_repeating_decimals_still_tie`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_ranking_service.py#L123)
- HTTP integration · [`test_trip_reads.py::test_ranking_sums_completed_episodes_and_preserves_nontrivial_ties`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L322)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-19 — Complete Trip](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L634) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L660-L671) | Only the creator completes an active trip on or after its end date with no unresolved episodes. Freeze writes and retain final ranking. |
| Rules | INV-17–19 and §13 |
| Use cases | [`CompleteTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L148), [`GetParticipantRanking`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/ranking_use_cases.py#L10) |
| API | POST /trips/{trip_id}/complete, GET /trips/{trip_id}/ranking |
| R1 · 240533a | Early, unauthorized and unresolved completion fails. DRAFT, SUBMITTED and VOTING are checked separately. Completed data resists writes and ranking survives restart. |
| R3 · PASS | Only the creator completed the trip on its end date. A future query parameter could not bypass the backend date. A draft and an episode awaiting the final vote blocked closure. Completed results matched the pre-closure snapshot after denied writes. |

- Public acceptance · [`test_lifecycle_guards_and_locked_membership`](../../tests/acceptance/test_trip_lifecycle.py)
- Public acceptance · [`test_populated_trip_remains_read_only_after_archival_and_restart`](../../tests/acceptance/test_trip_archive.py)
- Domain · [`test_trip.py::test_complete_failure_does_not_mutate`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L273)
- Application · [`test_trip_use_cases.py::test_unresolved_episodes_block_completion`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip_use_cases.py#L513)
- HTTP integration · [`test_trip_writes.py::test_completion_before_end_date_ignores_client_clock`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L560)
- HTTP integration · [`test_episode_writes.py::test_game_writes_are_rejected_for_non_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L583)
- HTTP integration · [`test_trip_writes.py::test_join_request_is_rejected_after_planned_state`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_writes.py#L498)
- Public API + SQLite · [`test_persistent_episode_workflow.py::test_complete_public_vertical_slice_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_episode_workflow.py#L71)

## [FR-20 — Archive Trip](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L675) — MVP · PASS

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L695-L705) | Only the creator archives a completed trip. Hide it from default results, retain member history and reject mutations. |
| Rules | INV-20–21 and §10.2 |
| Use cases | [`ArchiveTrip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_use_cases.py#L171), [`ListMyTrips`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L83) |
| API | POST /trips/{trip_id}/archive, GET /trips?archived=true |
| R1 · 240533a | Wrong states and actors fail. Archived trips leave the default list and remain visible to members. Separate checks reject game writes. |
| R3 · PASS | Only the creator archived the completed trip. After restart, members retained access to the same episodes, scores, ranking and participants. Outsiders were excluded. Writes failed and stored ballots were identical. |

- Public acceptance · [`test_populated_trip_remains_read_only_after_archival_and_restart`](../../tests/acceptance/test_trip_archive.py)
- Public acceptance · [`test_lifecycle_guards_and_locked_membership`](../../tests/acceptance/test_trip_lifecycle.py)
- Domain · [`test_trip.py::test_archive_rejects_wrong_state_without_mutation`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L309)
- Domain · [`test_trip.py::test_archive_requires_creator`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L318)
- Domain · [`test_trip.py::test_archive_preserves_game_data`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_trip.py#L298)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_trip_lifecycle_permissions_and_persistence`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L57)
- HTTP integration · [`test_episode_writes.py::test_game_writes_are_rejected_for_non_active_trip`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_episode_writes.py#L583)

## [FR-21 — Trip Dashboard](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L711) — MVP · PARZIALE

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L733-L744) | Members see persisted trip details, status, participants, episodes, scores and updated ranking, including final and archived views. Test API and frontend. |
| Rules | §15, INV-16 and INV-20 |
| Use cases | [`GetTripDashboard`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_read_use_cases.py#L99), [`ListMyTrips`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L83), [`GetTripParticipants`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/trip_read_use_cases.py#L68), [`ListTripEpisodes`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/episode_read_use_cases.py#L87), [`GetParticipantRanking`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/sillycation/application/ranking_use_cases.py#L10) |
| Workflow | NiceGUI trip overview and archive. Public reads listed in README. Aggregate route is internal. |
| R1 · 240533a | Internal projections and access checks exist. The public authentication test expects 404 on the aggregate route. Public OpenAPI omits it. |
| Gap | Coordinate the data contract with Arianna. Verify persisted updates, permissions, final and archived views through public API and browser. |

- Application · [`test_episode_read_use_cases.py::test_dashboard_trip_data_history_and_immutability`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/unit/test_episode_read_use_cases.py#L197)
- HTTP integration · [`test_trip_reads.py::test_episode_list_and_dashboard_preserve_draft_visibility_and_scores`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L207)
- HTTP integration · [`test_trip_reads.py::test_non_member_cannot_spoof_identity_to_bypass_use_case_authorization`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_trip_reads.py#L232)
- Public API + SQLite · [`test_http_authentication.py::test_real_login_reads_only_own_trips_and_survives_restart`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_http_authentication.py#L68)
- Public API + SQLite · [`test_persistent_trip_workflow.py::test_public_openapi_exposes_the_vertical_slice_operations`](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/tests/integration/api/test_persistent_trip_workflow.py#L186)

## [FR-22 — Episode Comments](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L750) — Optional extension · N/A

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L764-L773) | Members comment on their own active trip's episodes. Persist author and episode, deny outsiders and freeze comments after closure. |
| Rules | FR-22 and INV-20 |
| Use cases | No dedicated use case identified |
| Workflow | Episode discussion |
| No applicable run | Optional comments are outside this MVP. |
| Proposed follow-up | If selected, verify ownership, persistence, outsider reads and writes, and closure. |

No feature-specific test identified.

## [FR-23 — Episode Picture](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L777) — Optional extension · N/A

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L789-L798) | Allow one optional valid picture reference per episode with correct metadata and episode visibility. Reject invalid references and types. |
| Rules | FR-23 and §11 |
| Use cases | No dedicated use case identified |
| Workflow | Episode attachment |
| No applicable run | Optional pictures are outside this MVP. Creating an episode without a picture does not establish support. |
| Proposed follow-up | If selected, test absent, valid, invalid and unauthorized picture access. |

No feature-specific test identified.

## [FR-24 — Final Loser Picture and Penalty](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L802) — Optional extension · N/A

| Field | Trace |
| --- | --- |
| [Definition of Done](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/blob/240533aea67dc8afcb9a6b545684a4a2a203c577/docs/requirements_specification_final.md#L823-L834) | Identify all first-place losers, allow optional picture and penalty at completion, preserve immutable results on completed and archived dashboards. |
| Rules | INV-23 and §14 |
| Use cases | No dedicated use case identified |
| Workflow | Trip completion and final dashboard |
| No applicable run | Optional penalty and loser presentation are outside this MVP. Ranking alone is insufficient. |
| Proposed follow-up | If selected, verify single and tied losers, completion without attachments, retention and immutability. |

No feature-specific test identified.
