"""Read participant rankings without persisting or changing game data."""

from sillycation.application.lookups import get_trip
from sillycation.application.ports.repositories import EpisodeRepository, TripRepository
from sillycation.domain.errors import NotAuthorized
from sillycation.domain.identifiers import TripId, UserId
from sillycation.domain.services import RankingEntry, RankingService


class GetParticipantRanking:
    def __init__(self, trips: TripRepository, episodes: EpisodeRepository) -> None:
        self._trips = trips
        self._episodes = episodes

    def execute(
        self, *, trip_id: TripId, requested_by: UserId
    ) -> tuple[RankingEntry, ...]:
        """Read in any Trip state, using a caller-authenticated user identity.

        Position one identifies current leaders, not a declaration of final
        losers. Domain and technical repository errors propagate.
        """
        trip = get_trip(self._trips, trip_id)
        if not trip.is_participant(requested_by):
            raise NotAuthorized("Only Trip participants may read the ranking")
        episodes = self._episodes.find_by_trip(trip.id)
        return RankingService().calculate(trip, episodes)
