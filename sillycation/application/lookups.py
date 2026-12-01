"""Aggregate lookup shared by the use cases."""

from sillycation.application.ports.repositories import TripRepository
from sillycation.domain.errors import NotFound
from sillycation.domain.identifiers import TripId
from sillycation.domain.trip import Trip


def get_trip(trips: TripRepository, trip_id: TripId) -> Trip:
    """Return the Trip, or raise NotFound if it does not exist."""
    trip = trips.get_by_id(trip_id)
    if trip is None:
        raise NotFound("Trip not found")
    return trip
