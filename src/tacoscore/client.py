"""High-level client for the Sofascore API.

This is the only class most callers need. Construct one and call its methods:

    >>> client = SofascoreClient()
    >>> stats = client.event_statistics(15186861)
    >>> lineups = client.event_lineups(15186861)

For convenience, :meth:`SofascoreClient.fetch_full_match` performs the full
extraction in the recommended dependency order, skipping unnecessary calls.
"""

from __future__ import annotations

import contextlib
from typing import Any

from tacoscore.exceptions import NotFoundError
from tacoscore.http import HttpTransport
from tacoscore.models.actions import ActionStream
from tacoscore.models.event import FullMatch, PlayerMatchData
from tacoscore.models.heatmap import Heatmap
from tacoscore.models.graph import MatchGraph
from tacoscore.models.incidents import Incidents
from tacoscore.models.lineups import Lineups
from tacoscore.models.match_detail import EventDetail, EventManagers
from tacoscore.models.profile import PlayerProfile, SeasonPlayerStatistics, TeamProfile
from tacoscore.models.shotmap import Shotmap
from tacoscore.models.standings import Standings
from tacoscore.models.statistics import SinglePlayerStats, TeamStatistics
from tacoscore.models.tournament import MatchList, RoundList
from tacoscore.parsers import (
    parse_action_stream,
    parse_event_detail,
    parse_event_managers,
    parse_heatmap,
    parse_incidents,
    parse_lineups,
    parse_match_graph,
    parse_match_list,
    parse_player_profile,
    parse_round_list,
    parse_season_player_statistics,
    parse_shotmap,
    parse_single_player_stats,
    parse_standings,
    parse_team_profile,
    parse_team_statistics,
)
from tacoscore.rate_limiter import RateLimiter

DEFAULT_BASE_URL = "https://www.sofascore.com/api/v1"


class SofascoreClient:
    """Synchronous client for the Sofascore football API.

    Args:
        base_url: API root. Override only if Sofascore changes the host.
        rate_limit_seconds: Minimum seconds between outbound requests.
        rate_jitter_seconds: Random uniform noise added to each interval.
        timeout: Per-request timeout in seconds.
        max_retries: How many times to retry a 429 with exponential backoff.
        user_agent: Custom User-Agent string. A modern browser UA is used
            by default.

    Example:
        >>> client = SofascoreClient(rate_limit_seconds=2.0)
        >>> heatmap = client.player_heatmap(15186861, 868812)
        >>> print(heatmap.centroid())
        (73.5, 73.2)
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        rate_limit_seconds: float = 1.5,
        rate_jitter_seconds: float = 0.5,
        timeout: float = 30.0,
        max_retries: int = 3,
        user_agent: str | None = None,
    ) -> None:
        self._rate_limiter = RateLimiter(
            min_interval=rate_limit_seconds,
            jitter=rate_jitter_seconds,
        )
        self._http = HttpTransport(
            base_url=base_url,
            rate_limiter=self._rate_limiter,
            timeout=timeout,
            max_retries=max_retries,
            user_agent=user_agent,
        )

    # ----- low-level access -----

    def get_raw(self, path: str) -> dict[str, Any]:
        """Issue a GET against the API and return the raw JSON dict.

        Useful when you need a field the typed parsers don't surface yet.
        """
        return self._http.get(path)

    # ----- match-level endpoints -----

    def event(self, event_id: int) -> EventDetail:
        """Match metadata — teams, score, venue, referee, attendance."""
        raw = self._http.get(f"event/{event_id}")
        return parse_event_detail(raw)

    def event_incidents(self, event_id: int) -> Incidents:
        """Match timeline — goals, cards, substitutions, period markers."""
        raw = self._http.get(f"event/{event_id}/incidents")
        return parse_incidents(raw)

    def event_graph(self, event_id: int) -> MatchGraph:
        """Attack momentum graph (minute-by-minute pressure values)."""
        raw = self._http.get(f"event/{event_id}/graph")
        return parse_match_graph(raw)

    def event_managers(self, event_id: int) -> EventManagers:
        """Managers for both teams in a match."""
        raw = self._http.get(f"event/{event_id}/managers")
        return parse_event_managers(raw)

    def event_statistics(self, event_id: int) -> TeamStatistics:
        """Team statistics by period for one match."""
        raw = self._http.get(f"event/{event_id}/statistics")
        return parse_team_statistics(raw)

    def event_lineups(self, event_id: int) -> Lineups:
        """Lineups and per-player match statistics for one match."""
        raw = self._http.get(f"event/{event_id}/lineups")
        return parse_lineups(raw)

    # ----- player-level endpoints -----

    def player_heatmap(self, event_id: int, player_id: int) -> Heatmap:
        """Touch heatmap for one player in one match."""
        raw = self._http.get(f"event/{event_id}/player/{player_id}/heatmap")
        return parse_heatmap(raw)

    def player_actions(self, event_id: int, player_id: int) -> ActionStream:
        """Action stream (passes, dribbles, defensive, ball-carries).

        Sourced from the ``rating-breakdown`` endpoint.
        """
        raw = self._http.get(f"event/{event_id}/player/{player_id}/rating-breakdown")
        return parse_action_stream(raw)

    def player_shotmap(self, event_id: int, player_id: int) -> Shotmap:
        """Shot map for one player in one match."""
        raw = self._http.get(f"event/{event_id}/shotmap/player/{player_id}")
        return parse_shotmap(raw)

    def player_statistics(self, event_id: int, player_id: int) -> SinglePlayerStats:
        """Single-player match statistics.

        Note:
            The statistics block returned here is identical to the one
            nested inside :meth:`event_lineups` for the same player. Prefer
            ``event_lineups`` when you need stats for the whole team.
        """
        raw = self._http.get(f"event/{event_id}/player/{player_id}/statistics")
        return parse_single_player_stats(raw)

    # ----- tournament discovery -----

    def tournament_rounds(
        self, tournament_id: int, season_id: int
    ) -> RoundList:
        """List all rounds in a tournament season.

        Args:
            tournament_id: ``uniqueTournament`` ID. Examples: 16 = FIFA
                World Cup, 17 = Premier League, 7 = UEFA Champions League.
            season_id: The season ID within the tournament. Examples:
                58210 = World Cup 2026.

        Returns:
            :class:`RoundList` with ``current_round`` and a list of rounds.
            Group-stage rounds have ``round`` only; knockout rounds also
            include ``name`` and ``slug``.
        """
        raw = self._http.get(
            f"unique-tournament/{tournament_id}/season/{season_id}/rounds"
        )
        return parse_round_list(raw)

    def round_events(
        self,
        tournament_id: int,
        season_id: int,
        round_number: int,
        slug: str | None = None,
    ) -> MatchList:
        """List matches in a specific round.

        Args:
            tournament_id: ``uniqueTournament`` ID.
            season_id: Season ID.
            round_number: The numeric round identifier from
                :meth:`tournament_rounds`.
            slug: For named knockout rounds (e.g. ``"round-of-32"``), pass
                the slug. For group-stage rounds, leave as ``None``.

        Returns:
            :class:`MatchList` with one :class:`MatchSummary` per match.
            Each summary's ``event_id`` is the key for match-level endpoints.
        """
        if slug:
            path = (
                f"unique-tournament/{tournament_id}/season/{season_id}"
                f"/events/round/{round_number}/slug/{slug}"
            )
        else:
            path = (
                f"unique-tournament/{tournament_id}/season/{season_id}"
                f"/events/round/{round_number}"
            )
        raw = self._http.get(path)
        return parse_match_list(raw)

    def season_events(
        self, tournament_id: int, season_id: int
    ) -> dict[int, MatchList]:
        """Fetch every round's matches for one season. Slow -- rate-limited.

        Returns a dict keyed by round number. For a tournament with many
        rounds (e.g. a 38-game league season) this performs one request per
        round, so expect roughly ``rounds * rate_limit_seconds`` total time.
        """
        rounds = self.tournament_rounds(tournament_id, season_id)
        result: dict[int, MatchList] = {}
        for r in rounds.rounds:
            result[r.round] = self.round_events(
                tournament_id, season_id, r.round, r.slug
            )
        return result

    # ----- standings & profiles -----

    def tournament_standings(
        self,
        tournament_id: int,
        season_id: int,
        table_type: str = "total",
    ) -> Standings:
        """League table for a tournament season.

        Args:
            table_type: ``"total"``, ``"home"``, or ``"away"``.
        """
        raw = self._http.get(
            f"unique-tournament/{tournament_id}/season/{season_id}/standings/{table_type}"
        )
        return parse_standings(raw)

    def team(self, team_id: int) -> TeamProfile:
        """Team profile — logo, country, venue, manager."""
        raw = self._http.get(f"team/{team_id}")
        return parse_team_profile(raw)

    def player(self, player_id: int) -> PlayerProfile:
        """Player profile — bio, position, market value."""
        raw = self._http.get(f"player/{player_id}")
        return parse_player_profile(raw)

    def player_season_statistics(
        self,
        player_id: int,
        tournament_id: int,
        season_id: int,
    ) -> SeasonPlayerStatistics:
        """Season aggregate statistics for one player in one competition."""
        raw = self._http.get(
            f"player/{player_id}/unique-tournament/{tournament_id}/season/{season_id}/statistics/overall"
        )
        return parse_season_player_statistics(raw)

    def team_events(self, team_id: int, page: int = 0) -> MatchList:
        """Recent and upcoming fixtures for a team."""
        raw = self._http.get(f"team/{team_id}/events/last/{page}")
        return parse_match_list(raw)

    # ----- high-level workflow -----

    def fetch_full_match(
        self,
        event_id: int,
        skip_no_minutes: bool = True,
        skip_no_shots: bool = True,
    ) -> FullMatch:
        """Fetch every endpoint for one match in the recommended order.

        Args:
            event_id: Sofascore event ID.
            skip_no_minutes: If True, skip heatmap / actions / shotmap calls
                for players with zero minutes (default).
            skip_no_shots: If True, skip the shotmap call for players who
                took zero shots (default).

        Returns:
            :class:`FullMatch` with team statistics, lineups, and a
            per-player dict of heatmap / actions / shotmap.
        """
        team_stats = self.event_statistics(event_id)
        lineups = self.event_lineups(event_id)

        event_detail: EventDetail | None = None
        incidents: Incidents | None = None
        graph: MatchGraph | None = None
        managers: EventManagers | None = None

        with contextlib.suppress(NotFoundError):
            event_detail = self.event(event_id)
        with contextlib.suppress(NotFoundError):
            incidents = self.event_incidents(event_id)
        with contextlib.suppress(NotFoundError):
            graph = self.event_graph(event_id)
        with contextlib.suppress(NotFoundError):
            managers = self.event_managers(event_id)

        player_data: dict[int, PlayerMatchData] = {}

        for entry in lineups.all_players():
            stats = entry.statistics
            if skip_no_minutes and not entry.played:
                continue

            heatmap: Heatmap | None = None
            actions: ActionStream | None = None
            shotmap: Shotmap | None = None

            with contextlib.suppress(NotFoundError):
                heatmap = self.player_heatmap(event_id, entry.player.id)

            with contextlib.suppress(NotFoundError):
                actions = self.player_actions(event_id, entry.player.id)

            if not skip_no_shots or stats.total_shots > 0:
                with contextlib.suppress(NotFoundError):
                    shotmap = self.player_shotmap(event_id, entry.player.id)

            player_data[entry.player.id] = PlayerMatchData(
                player_id=entry.player.id,
                heatmap=heatmap,
                actions=actions,
                shotmap=shotmap,
            )

        return FullMatch(
            event_id=event_id,
            team_statistics=team_stats,
            lineups=lineups,
            player_data=player_data,
            event_detail=event_detail,
            incidents=incidents,
            graph=graph,
            managers=managers,
        )

    # ----- lifecycle -----

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self) -> SofascoreClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
