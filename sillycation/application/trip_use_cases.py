"""Trip workflows coordinating repository ports and domain operations.

The caller supplies authenticated actor identities, system-allocated identifiers
and invitation codes, and the current date. Generation and authentication are
outside these use cases. Errors are the classes of sillycation.domain.errors.
"""

from datetime import date
from typing import Optional

from sillycation.application.lookups import get_trip
from sillycation.application.ports.repositories import (
    EpisodeRepository,
    TripRepository,
    UserRepository,
)
from sillycation.domain.errors import Duplicate, InvalidState, NotFound
from sillycation.domain.identifiers import JoinRequestId, TripId, UserId
from sillycation.domain.services import TripConflictService
from sillycation.domain.trip import JoinRequest, Trip
from sillycation.domain.value_objects import InvitationCode, TripPeriod


def _has_conflict(trips: TripRepository, user_id: UserId, trip: Trip) -> bool:
    existing = trips.find_active_or_planned_trips_by_participant(user_id)
    return TripConflictService().has_trip_conflict(
        user_id, trip.period, (other for other in existing if other.id != trip.id)
    )


class CreateTrip:
    def __init__(self, trips: TripRepository, users: UserRepository) -> None:
        self._trips = trips
        self._users = users

    def execute(
        self,
        *,
        trip_id: TripId,
        name: str,
        creator_id: UserId,
        start_date: date,
        end_date: date,
        invitation_code: InvitationCode,
        description: Optional[str] = None,
    ) -> Trip:
        """Create after checking creator, identity, invitation and overlap.

        Uniqueness lookups are preflight checks, not a concurrency guarantee.
        A future persistence adapter must enforce uniqueness atomically.
        """
        if self._users.get_by_id(creator_id) is None:
            raise NotFound("User not found")
        period = TripPeriod(start_date, end_date)
        if self._trips.get_by_id(trip_id) is not None:
            raise Duplicate("Trip identity already exists")
        if self._trips.get_by_invitation_code(invitation_code) is not None:
            raise Duplicate("Invitation code already exists")
        trip = Trip(trip_id, name, creator_id, period, invitation_code, description)
        if _has_conflict(self._trips, creator_id, trip):
            raise InvalidState("Trip periods overlap")
        return self._trips.save(trip)


class RequestJoinTrip:
    def __init__(self, trips: TripRepository, users: UserRepository) -> None:
        self._trips = trips
        self._users = users

    def execute(
        self,
        *,
        invitation_code: InvitationCode,
        request_id: JoinRequestId,
        user_id: UserId,
    ) -> JoinRequest:
        if self._users.get_by_id(user_id) is None:
            raise NotFound("User not found")
        trip = self._trips.get_by_invitation_code(invitation_code)
        if trip is None:
            raise NotFound("Trip invitation code not found")
        if _has_conflict(self._trips, user_id, trip):
            raise InvalidState("Trip periods overlap")
        trip.request_to_join(request_id, user_id)
        saved = self._trips.save(trip)
        return saved.get_join_request(request_id)


class ApproveJoinRequest:
    def __init__(self, trips: TripRepository) -> None:
        self._trips = trips

    def execute(
        self,
        *,
        trip_id: TripId,
        request_id: JoinRequestId,
        requested_by: UserId,
    ) -> JoinRequest:
        """Return APPROVED, or REJECTED specifically because of an overlap.

        Both domain decision methods enforce creator, PLANNED and PENDING
        before changing membership or requests. Invalid operations never save.
        """
        trip = get_trip(self._trips, trip_id)
        request = trip.get_join_request(request_id)
        if _has_conflict(self._trips, request.user_id, trip):
            trip.reject_join_request(request_id, requested_by=requested_by)
        else:
            trip.approve_join_request(request_id, requested_by=requested_by)
        saved = self._trips.save(trip)
        return saved.get_join_request(request_id)


class RejectJoinRequest:
    def __init__(self, trips: TripRepository) -> None:
        self._trips = trips

    def execute(
        self,
        *,
        trip_id: TripId,
        request_id: JoinRequestId,
        requested_by: UserId,
    ) -> JoinRequest:
        trip = get_trip(self._trips, trip_id)
        trip.reject_join_request(request_id, requested_by=requested_by)
        saved = self._trips.save(trip)
        return saved.get_join_request(request_id)


class ActivateTrip:
    def __init__(self, trips: TripRepository) -> None:
        self._trips = trips

    def execute(
        self,
        *,
        trip_id: TripId,
        requested_by: UserId,
        current_date: date,
    ) -> Trip:
        trip = get_trip(self._trips, trip_id)
        trip.activate(requested_by=requested_by, current_date=current_date)
        return self._trips.save(trip)


class CompleteTrip:
    def __init__(self, trips: TripRepository, episodes: EpisodeRepository) -> None:
        self._trips = trips
        self._episodes = episodes

    def execute(
        self, *, trip_id: TripId, requested_by: UserId, current_date: date
    ) -> Trip:
        """Complete using current unresolved Episodes, without modifying them.

        The query and save do not provide an atomic concurrency guarantee.
        Domain and technical repository errors propagate unchanged.
        """
        trip = get_trip(self._trips, trip_id)
        unresolved = self._episodes.find_unresolved_by_trip(trip.id)
        trip.complete(
            requested_by=requested_by,
            current_date=current_date,
            has_unresolved_episodes=bool(unresolved),
        )
        return self._trips.save(trip)


class ArchiveTrip:
    def __init__(self, trips: TripRepository) -> None:
        self._trips = trips

    def execute(self, *, trip_id: TripId, requested_by: UserId) -> Trip:
        """Archive a completed Trip; its Episodes and ranking remain available."""
        trip = get_trip(self._trips, trip_id)
        trip.archive(requested_by=requested_by)
        return self._trips.save(trip)
