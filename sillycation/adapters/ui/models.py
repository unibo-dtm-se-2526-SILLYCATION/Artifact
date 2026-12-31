"""Display models for the versioned API. Scores and permissions come from the server."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class Trip(BaseModel):
    id: str
    name: str
    creator_id: str
    start_date: date
    end_date: date
    status: str
    description: str | None = None

    @property
    def dates(self) -> str:
        return f"{self.start_date:%d/%m/%Y} – {self.end_date:%d/%m/%Y}"

    @property
    def url(self) -> str:
        return f"/viaggio/{self.id}"


class Episode(BaseModel):
    id: str
    author_id: str
    protagonist_id: str
    title: str
    description: str
    date: date
    status: str
    score: Decimal | None


class Progress(BaseModel):
    received: int
    expected: int
    has_voted: bool
    can_vote: bool


class Participant(BaseModel):
    user_id: str


class JoinRequest(Participant):
    id: str


class Rank(Participant):
    score: Decimal
    position: int


class Dashboard(BaseModel):
    trip: Trip
    viewer_id: str
    usernames: dict[str, str]
    participants: list[Participant]
    pending: list[JoinRequest]
    episodes: list[Episode]
    voting: dict[str, Progress]
    ranking: list[Rank]
    transition_block: str | None

    @property
    def creator(self) -> bool:
        return self.viewer_id == self.trip.creator_id

    @property
    def closed(self) -> bool:
        return self.trip.status in ("COMPLETED", "ARCHIVED")

    def name(self, user_id: str) -> str:
        return self.usernames.get(user_id, "Partecipante")

    def episode(self, episode_id: str) -> Episode | None:
        return next((e for e in self.episodes if e.id == episode_id), None)
