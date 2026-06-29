"""Tournament discovery models — rounds and per-round match summaries.

These models cover Sofascore's tournament navigation endpoints, which let you
list all rounds in a season and then list every match in a given round. The
``event_id`` on each :class:`MatchSummary` is the primary key for the match-
level endpoints (lineups, shotmap, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from tacoscore.models.team import Team


@dataclass(frozen=True)
class Round:
    """One round in a tournament season.

    Group-stage rounds in a cup competition typically have only ``round``
    populated (e.g. ``Round(round=1)``). Knockout rounds also carry a
    ``name`` and ``slug`` (e.g. ``"Round of 32"`` / ``"round-of-32"``).
    """

    round: int
    name: str | None = None
    slug: str | None = None

    @property
    def is_knockout(self) -> bool:
        """True for named knockout rounds, False for plain group rounds."""
        return self.name is not None


@dataclass
class RoundList:
    """All rounds in one tournament season, plus the currently active one."""

    current_round: int | None
    rounds: list[Round] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def by_number(self, round_number: int) -> Round | None:
        """Find a round by its numeric identifier."""
        return next((r for r in self.rounds if r.round == round_number), None)

    def by_slug(self, slug: str) -> Round | None:
        """Find a knockout round by its URL slug (e.g. ``round-of-32``)."""
        return next((r for r in self.rounds if r.slug == slug), None)

    def knockout_rounds(self) -> list[Round]:
        """Only the named (knockout) rounds."""
        return [r for r in self.rounds if r.is_knockout]

    def group_rounds(self) -> list[Round]:
        """Only the unnamed (group-stage) rounds."""
        return [r for r in self.rounds if not r.is_knockout]

    def to_dataframe(self) -> Any:
        """Export rounds to a pandas DataFrame."""
        from tacoscore.dataframe import rounds_to_dataframe

        return rounds_to_dataframe(self)


@dataclass(frozen=True)
class MatchScore:
    """Score breakdown for one side of a match.

    All fields are ``None`` for matches that have not started.
    """

    current: int | None = None
    display: int | None = None
    period1: int | None = None
    period2: int | None = None
    normaltime: int | None = None


@dataclass
class MatchSummary:
    """Lightweight match record returned by the round-events endpoint.

    Attributes:
        event_id: Sofascore event ID -- pass this to match-level endpoints
            (lineups, shotmap, etc.) to retrieve full details.
        slug: URL-friendly identifier (e.g. ``"canada-south-africa"``).
        custom_id: Sofascore's internal short ID.
        start_timestamp: Kickoff time (UTC).
        status_type: One of ``"notstarted"``, ``"inprogress"``,
            ``"finished"``, ``"postponed"``, ``"canceled"``.
        status_code: Numeric status code.
        status_description: Human-readable status (``"Not started"``,
            ``"Ended"``, etc.).
        home_team: The home team. (Team object, less detail than the lineups
            endpoint provides.)
        away_team: The away team.
        home_score: Home side's score breakdown.
        away_score: Away side's score breakdown.
        winner_code: ``1`` = home won, ``2`` = away won, ``3`` = draw,
            ``None`` if not yet finished.
        round_number / round_name / round_slug: Round metadata. ``name`` and
            ``slug`` are ``None`` for group-stage rounds.
        tournament_name / unique_tournament_id: The competition the match
            belongs to.
        season_id / season_name / season_year: The season.
        has_xg / has_player_statistics / has_player_heatmap /
            has_highlights: Capability flags telling you which downstream
            endpoints will return useful data for this match.
        raw: Original API JSON.
    """

    event_id: int
    slug: str
    custom_id: str | None
    start_timestamp: datetime
    status_type: str
    status_code: int
    status_description: str
    home_team: Team
    away_team: Team
    home_score: MatchScore
    away_score: MatchScore
    winner_code: int | None
    round_number: int | None
    round_name: str | None
    round_slug: str | None
    tournament_name: str | None
    unique_tournament_id: int | None
    season_id: int | None
    season_name: str | None
    season_year: str | None
    has_xg: bool
    has_player_statistics: bool
    has_player_heatmap: bool
    has_highlights: bool
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def is_finished(self) -> bool:
        return self.status_type == "finished"

    @property
    def is_live(self) -> bool:
        return self.status_type == "inprogress"

    @property
    def is_upcoming(self) -> bool:
        return self.status_type == "notstarted"

    @property
    def winner(self) -> Team | None:
        """The winning team if finished, else ``None`` (also ``None`` on a draw)."""
        if self.winner_code == 1:
            return self.home_team
        if self.winner_code == 2:
            return self.away_team
        return None

    @property
    def display_score(self) -> str:
        """Short readable score string. ``"-"`` for matches without a score yet."""
        h = self.home_score.display
        a = self.away_score.display
        if h is None or a is None:
            return "-:-"
        return f"{h}-{a}"

    def __str__(self) -> str:
        return (
            f"{self.start_timestamp:%Y-%m-%d %H:%M} | "
            f"{self.home_team.name} {self.display_score} {self.away_team.name} "
            f"({self.status_description})"
        )

    @classmethod
    def from_unix(cls, ts: int) -> datetime:
        """Helper: convert a Unix timestamp to a UTC-aware datetime."""
        return datetime.fromtimestamp(ts, tz=timezone.utc)


@dataclass
class MatchList:
    """All matches returned for one round of a tournament season."""

    events: list[MatchSummary] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def __len__(self) -> int:
        return len(self.events)

    def __iter__(self):  # type: ignore[no-untyped-def]
        return iter(self.events)

    def by_team(self, name_or_code: str) -> list[MatchSummary]:
        """Filter matches involving a team (by full name or 3-letter code).

        Match is case-insensitive against both full team name and
        ``nameCode`` (e.g. ``"BRA"`` for Brazil).
        """
        needle = name_or_code.lower()
        out: list[MatchSummary] = []
        for ev in self.events:
            home_name = (ev.home_team.name or "").lower()
            away_name = (ev.away_team.name or "").lower()
            home_code = (ev.home_team.name_code or "").lower()
            away_code = (ev.away_team.name_code or "").lower()
            if needle in {home_name, away_name, home_code, away_code}:
                out.append(ev)
        return out

    @property
    def finished(self) -> list[MatchSummary]:
        return [e for e in self.events if e.is_finished]

    @property
    def upcoming(self) -> list[MatchSummary]:
        return [e for e in self.events if e.is_upcoming]

    @property
    def live(self) -> list[MatchSummary]:
        return [e for e in self.events if e.is_live]

    def to_dataframe(self) -> Any:
        """Export matches to a pandas DataFrame."""
        from tacoscore.dataframe import matches_to_dataframe

        return matches_to_dataframe(self)
