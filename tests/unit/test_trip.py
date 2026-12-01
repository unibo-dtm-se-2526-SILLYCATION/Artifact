from copy import deepcopy
from dataclasses import FrozenInstanceError
from datetime import date

import pytest

from sillycation.domain.errors import (
    Duplicate,
    InvalidData,
    InvalidState,
    NotAuthorized,
)
from sillycation.domain.identifiers import JoinRequestId, TripId, UserId
from sillycation.domain.trip import Participant, Trip, TripStatus
from sillycation.domain.value_objects import InvitationCode, TripPeriod


CREATOR = UserId("creator")
GUEST = UserId("guest")
START = date(2026, 10, 10)
END = date(2026, 10, 15)


def admit(trip, user_id, *, requested_by):
    request = trip.request_to_join(JoinRequestId(user_id.value), user_id)
    trip.approve_join_request(request.id, requested_by=requested_by)


@pytest.fixture
def trip():
    return Trip(
        id=TripId("trip-1"),
        name="Autumn holiday",
        creator_id=CREATOR,
        period=TripPeriod(START, END),
        invitation_code=InvitationCode("invite-1"),
    )


def test_trip_creation_starts_planned_with_creator_as_only_participant(trip):
    assert trip.id == TripId("trip-1")
    assert trip.name == "Autumn holiday"
    assert trip.creator_id == CREATOR
    assert trip.period == TripPeriod(START, END)
    assert trip.invitation_code == InvitationCode("invite-1")
    assert trip.description is None
    assert trip.status is TripStatus.PLANNED
    assert trip.participants == frozenset({Participant(trip.id, CREATOR)})


def test_trip_can_have_description_and_single_day_period():
    trip = Trip(
        TripId("day-trip"),
        "Day trip",
        CREATOR,
        TripPeriod(START, START),
        InvitationCode("invite"),
        "A day away",
    )
    assert trip.description == "A day away"
    assert trip.period.start_date == trip.period.end_date == START


def test_invalid_dates_are_rejected_by_trip_period():
    with pytest.raises(InvalidData):
        Trip(
            TripId("trip"),
            "Holiday",
            CREATOR,
            TripPeriod(END, START),
            InvitationCode("invite"),
        )


@pytest.mark.parametrize("name", [None, "", "   "])
def test_name_cannot_be_missing_or_blank(name):
    with pytest.raises(InvalidData, match="name"):
        Trip(
            TripId("trip"),
            name,
            CREATOR,
            TripPeriod(START, END),
            InvitationCode("invite"),
        )


def test_only_approved_users_are_participants(trip):
    request = trip.request_to_join(JoinRequestId("request"), GUEST)
    assert trip.is_participant(CREATOR)
    assert not trip.is_participant(GUEST)

    trip.approve_join_request(request.id, requested_by=CREATOR)
    assert trip.is_participant(GUEST)


def test_participant_identity_is_user_and_trip():
    participant = Participant(TripId("trip-1"), CREATOR)
    assert participant == Participant(TripId("trip-1"), UserId("creator"))
    assert participant != Participant(TripId("trip-2"), CREATOR)
    assert participant != Participant(TripId("trip-1"), GUEST)


@pytest.mark.parametrize(
    "attribute,value", [("trip_id", TripId("other")), ("user_id", GUEST)]
)
def test_participant_identity_cannot_be_changed(attribute, value):
    participant = Participant(TripId("trip-1"), CREATOR)
    with pytest.raises(FrozenInstanceError):
        setattr(participant, attribute, value)


def test_creator_can_add_participant_while_planned(trip):
    admit(trip, GUEST, requested_by=CREATOR)
    assert trip.participants == frozenset(
        {
            Participant(trip.id, CREATOR),
            Participant(trip.id, GUEST),
        }
    )
    assert trip.status is TripStatus.PLANNED


@pytest.mark.parametrize("user_id", [CREATOR, GUEST])
def test_duplicate_membership_is_rejected_without_changing_participants(trip, user_id):
    admit(trip, GUEST, requested_by=CREATOR)
    before = trip.participants
    with pytest.raises(Duplicate):
        admit(trip, user_id, requested_by=CREATOR)
    assert trip.participants == before


@pytest.mark.parametrize("actor", [GUEST, UserId("outsider")])
def test_only_creator_can_add_participants(trip, actor):
    admit(trip, GUEST, requested_by=CREATOR)
    before = trip.participants
    with pytest.raises(NotAuthorized):
        admit(trip, UserId("new-user"), requested_by=actor)
    assert trip.participants == before


def test_participant_collection_is_an_immutable_snapshot(trip):
    snapshot = trip.participants
    with pytest.raises(AttributeError):
        snapshot.clear()
    admit(trip, GUEST, requested_by=CREATOR)
    assert snapshot == frozenset({Participant(trip.id, CREATOR)})
    assert len(trip.participants) == 2


@pytest.mark.parametrize(
    "attribute,value",
    [
        ("id", TripId("other")),
        ("name", "Other trip"),
        ("creator_id", GUEST),
        ("period", TripPeriod(END, END)),
        ("invitation_code", InvitationCode("other")),
        ("description", "Other description"),
        ("status", TripStatus.ACTIVE),
        ("status", TripStatus.COMPLETED),
        ("status", TripStatus.ARCHIVED),
        ("participants", frozenset()),
    ],
)
def test_aggregate_state_cannot_be_reassigned_directly(trip, attribute, value):
    with pytest.raises(AttributeError):
        setattr(trip, attribute, value)


@pytest.mark.parametrize("today", [START, END, date(2026, 10, 16)])
def test_creator_can_activate_on_or_after_start_date(trip, today):
    admit(trip, GUEST, requested_by=CREATOR)
    before = trip.participants
    trip.activate(requested_by=CREATOR, current_date=today)
    assert trip.status is TripStatus.ACTIVE
    assert trip.participants == before


def test_activation_before_start_date_is_rejected(trip):
    admit(trip, GUEST, requested_by=CREATOR)
    with pytest.raises(InvalidState):
        trip.activate(requested_by=CREATOR, current_date=date(2026, 10, 9))
    assert trip.status is TripStatus.PLANNED


def test_activation_requires_at_least_two_participants(trip):
    with pytest.raises(InvalidState):
        trip.activate(requested_by=CREATOR, current_date=START)
    assert trip.status is TripStatus.PLANNED


@pytest.mark.parametrize("actor", [GUEST, UserId("outsider")])
def test_only_creator_can_activate(trip, actor):
    admit(trip, GUEST, requested_by=CREATOR)
    with pytest.raises(NotAuthorized):
        trip.activate(requested_by=actor, current_date=START)
    assert trip.status is TripStatus.PLANNED


def test_active_trip_cannot_be_activated_again(trip):
    admit(trip, GUEST, requested_by=CREATOR)
    trip.activate(requested_by=CREATOR, current_date=START)
    with pytest.raises(InvalidState):
        trip.activate(requested_by=CREATOR, current_date=START)
    assert trip.status is TripStatus.ACTIVE


def test_active_trip_membership_is_locked(trip):
    admit(trip, GUEST, requested_by=CREATOR)
    trip.activate(requested_by=CREATOR, current_date=START)
    before = trip.participants
    with pytest.raises(InvalidState):
        admit(trip, UserId("late-guest"), requested_by=CREATOR)
    assert trip.participants == before


def test_active_trip_cannot_return_to_planned(trip):
    admit(trip, GUEST, requested_by=CREATOR)
    trip.activate(requested_by=CREATOR, current_date=START)
    with pytest.raises(AttributeError):
        trip.status = TripStatus.PLANNED
    assert trip.status is TripStatus.ACTIVE


def test_membership_is_owned_by_each_trip(trip):
    other = Trip(
        TripId("other"), "Other", CREATOR, TripPeriod(END, END), InvitationCode("other")
    )
    admit(trip, GUEST, requested_by=CREATOR)
    assert other.participants == frozenset({Participant(other.id, CREATOR)})


def reach_state(trip, status):
    if status is TripStatus.PLANNED:
        return
    admit(trip, GUEST, requested_by=CREATOR)
    trip.request_to_join(JoinRequestId("pending"), UserId("pending"))
    trip.activate(requested_by=CREATOR, current_date=START)
    if status in (TripStatus.COMPLETED, TripStatus.ARCHIVED):
        trip.complete(
            requested_by=CREATOR, current_date=END, has_unresolved_episodes=False
        )
    if status is TripStatus.ARCHIVED:
        trip.archive(requested_by=CREATOR)


@pytest.mark.parametrize("today", [END, date(2026, 10, 16)])
def test_complete_at_or_after_end_preserves_game_data(trip, today):
    reach_state(trip, TripStatus.ACTIVE)
    before = deepcopy(vars(trip))
    assert (
        trip.complete(
            requested_by=CREATOR, current_date=today, has_unresolved_episodes=False
        )
        is None
    )
    before["_status"] = TripStatus.COMPLETED
    assert vars(trip) == before


@pytest.mark.parametrize(
    "invalid",
    [
        "early",
        "unresolved",
        "participant",
        "outsider",
        "planned",
        "completed",
        "archived",
    ],
)
def test_complete_failure_does_not_mutate(trip, invalid):
    status = {
        "planned": TripStatus.PLANNED,
        "completed": TripStatus.COMPLETED,
        "archived": TripStatus.ARCHIVED,
    }.get(invalid, TripStatus.ACTIVE)
    reach_state(trip, status)
    before = deepcopy(vars(trip))
    actor = (
        GUEST
        if invalid == "participant"
        else UserId("outsider")
        if invalid == "outsider"
        else CREATOR
    )
    expected = NotAuthorized if invalid in ("participant", "outsider") else InvalidState
    with pytest.raises(expected):
        trip.complete(
            requested_by=actor,
            current_date=START if invalid == "early" else END,
            has_unresolved_episodes=invalid == "unresolved",
        )
    assert vars(trip) == before


def test_archive_preserves_game_data(trip):
    reach_state(trip, TripStatus.COMPLETED)
    before = deepcopy(vars(trip))
    assert trip.archive(requested_by=CREATOR) is None
    before["_status"] = TripStatus.ARCHIVED
    assert vars(trip) == before


@pytest.mark.parametrize(
    "status", [TripStatus.PLANNED, TripStatus.ACTIVE, TripStatus.ARCHIVED]
)
def test_archive_rejects_wrong_state_without_mutation(trip, status):
    reach_state(trip, status)
    before = deepcopy(vars(trip))
    with pytest.raises(InvalidState):
        trip.archive(requested_by=CREATOR)
    assert vars(trip) == before


@pytest.mark.parametrize("actor", [GUEST, UserId("outsider")])
def test_archive_requires_creator(trip, actor):
    reach_state(trip, TripStatus.COMPLETED)
    before = deepcopy(vars(trip))
    with pytest.raises(NotAuthorized):
        trip.archive(requested_by=actor)
    assert vars(trip) == before
