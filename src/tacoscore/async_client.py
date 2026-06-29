"""Async client for the Sofascore API.

Mirror of :class:`tacoscore.client.SofascoreClient` with ``async def``
methods and an ``httpx.AsyncClient`` under the hood. Use this when you need
to integrate with an existing asyncio application (FastAPI, Discord bots,
background jobs).

Important:
    Async **does not make scraping faster** — the rate limiter is the
    bottleneck and it's shared across all concurrent calls. The benefit is
    that *other coroutines* can do work while waiting for the next request
    slot, which matters in event-driven applications but not in a simple
    extraction script. For batch extraction, the sync client is just as
    fast and simpler.

Example::

    import asyncio
    from tacoscore import AsyncSofascoreClient

    async def main():
        async with AsyncSofascoreClient() as client:
            stats = await client.event_statistics(15186861)
            lineups = await client.event_lineups(15186861)
            print(f"{lineups.home.formation} vs {lineups.away.formation}")

    asyncio.run(main())
"""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any

from tacoscore.async_http import AsyncHttpTransport
from tacoscore.async_rate_limiter import AsyncRateLimiter
from tacoscore.client import DEFAULT_BASE_URL
from tacoscore.exceptions import NotFoundError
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


class AsyncSofascoreClient:
    """Async client for the Sofascore football API.

    Construction options match :class:`SofascoreClient`. Use as an async
    context manager so the connection pool closes cleanly.

    Example:
        >>> async with AsyncSofascoreClient(rate_limit_seconds=2.0) as client:
        ...     heatmap = await client.player_heatmap(15186861, 868812)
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
        self._rate_limiter = AsyncRateLimiter(
            min_interval=rate_limit_seconds,
            jitter=rate_jitter_seconds,
        )
        self._http = AsyncHttpTransport(
            base_url=base_url,
            rate_limiter=self._rate_limiter,
            timeout=timeout,
            max_retries=max_retries,
            user_agent=user_agent,
        )

    # ----- low-level access -----

    async def get_raw(self, path: str) -> dict[str, Any]:
        """Issue a GET against the API and return the raw JSON dict."""
        return await self._http.get(path)

    # ----- match-level endpoints -----

    async def event(self, event_id: int) -> EventDetail:
        """Match metadata — teams, score, venue, referee, attendance."""
        raw = await self._http.get(f"event/{event_id}")
        return parse_event_detail(raw)

    async def event_incidents(self, event_id: int) -> Incidents:
        """Match timeline — goals, cards, substitutions, period markers."""
        raw = await self._http.get(f"event/{event_id}/incidents")
        return parse_incidents(raw)

    async def event_graph(self, event_id: int) -> MatchGraph:
        """Attack momentum graph (minute-by-minute pressure values)."""
        raw = await self._http.get(f"event/{event_id}/graph")
        return parse_match_graph(raw)

    async def event_managers(self, event_id: int) -> EventManagers:
        """Managers for both teams in a match."""
        raw = await self._http.get(f"event/{event_id}/managers")
        return parse_event_managers(raw)

    async def event_statistics(self, event_id: int) -> TeamStatistics:
        """Team statistics by period for one match."""
        raw = await self._http.get(f"event/{event_id}/statistics")
        return parse_team_statistics(raw)

    async def event_lineups(self, event_id: int) -> Lineups:
        """Lineups and per-player match statistics."""
        raw = await self._http.get(f"event/{event_id}/lineups")
        return parse_lineups(raw)

    # ----- player-level endpoints -----

    async def player_heatmap(self, event_id: int, player_id: int) -> Heatmap:
        """Touch heatmap for one player in one match."""
        raw = await self._http.get(f"event/{event_id}/player/{player_id}/heatmap")
        return parse_heatmap(raw)

    async def player_actions(self, event_id: int, player_id: int) -> ActionStream:
        """Action stream (passes, dribbles, defensive, ball-carries)."""
        raw = await self._http.get(
            f"event/{event_id}/player/{player_id}/rating-breakdown"
        )
        return parse_action_stream(raw)

    async def player_shotmap(self, event_id: int, player_id: int) -> Shotmap:
        """Shot map for one player in one match."""
        raw = await self._http.get(f"event/{event_id}/shotmap/player/{player_id}")
        return parse_shotmap(raw)

    async def player_statistics(
        self, event_id: int, player_id: int
    ) -> SinglePlayerStats:
        """Single-player match statistics."""
        raw = await self._http.get(f"event/{event_id}/player/{player_id}/statistics")
        return parse_single_player_stats(raw)

    # ----- tournament discovery -----

    async def tournament_rounds(
        self, tournament_id: int, season_id: int
    ) -> RoundList:
        """List all rounds in a tournament season."""
        raw = await self._http.get(
            f"unique-tournament/{tournament_id}/season/{season_id}/rounds"
        )
        return parse_round_list(raw)

    async def round_events(
        self,
        tournament_id: int,
        season_id: int,
        round_number: int,
        slug: str | None = None,
    ) -> MatchList:
        """List matches in a specific round."""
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
        raw = await self._http.get(path)
        return parse_match_list(raw)

    async def season_events(
        self, tournament_id: int, season_id: int
    ) -> dict[int, MatchList]:
        """Fetch every round's matches for one season concurrently.

        Per-round calls are launched via ``asyncio.gather``; the shared rate
        limiter still serializes them, so total time is the same as the sync
        version. Async lets *other* coroutines do work in the meantime.
        """
        rounds = await self.tournament_rounds(tournament_id, season_id)

        async def _fetch_round(round_number: int, slug: str | None) -> tuple[int, MatchList]:
            ml = await self.round_events(tournament_id, season_id, round_number, slug)
            return round_number, ml

        tasks = [_fetch_round(r.round, r.slug) for r in rounds.rounds]
        results = await asyncio.gather(*tasks) if tasks else []
        return dict(results)

    # ----- standings & profiles -----

    async def tournament_standings(
        self,
        tournament_id: int,
        season_id: int,
        table_type: str = "total",
    ) -> Standings:
        """League table for a tournament season."""
        raw = await self._http.get(
            f"unique-tournament/{tournament_id}/season/{season_id}/standings/{table_type}"
        )
        return parse_standings(raw)

    async def team(self, team_id: int) -> TeamProfile:
        """Team profile — logo, country, venue, manager."""
        raw = await self._http.get(f"team/{team_id}")
        return parse_team_profile(raw)

    async def player(self, player_id: int) -> PlayerProfile:
        """Player profile — bio, position, market value."""
        raw = await self._http.get(f"player/{player_id}")
        return parse_player_profile(raw)

    async def player_season_statistics(
        self,
        player_id: int,
        tournament_id: int,
        season_id: int,
    ) -> SeasonPlayerStatistics:
        """Season aggregate statistics for one player in one competition."""
        raw = await self._http.get(
            f"player/{player_id}/unique-tournament/{tournament_id}/season/{season_id}/statistics/overall"
        )
        return parse_season_player_statistics(raw)

    async def team_events(self, team_id: int, page: int = 0) -> MatchList:
        """Recent and upcoming fixtures for a team."""
        raw = await self._http.get(f"team/{team_id}/events/last/{page}")
        return parse_match_list(raw)

    # ----- high-level workflow -----

    async def fetch_full_match(
        self,
        event_id: int,
        skip_no_minutes: bool = True,
        skip_no_shots: bool = True,
    ) -> FullMatch:
        """Fetch every endpoint for one match.

        Match-level calls run sequentially (they depend on each other).
        Per-player calls are launched concurrently via ``asyncio.gather`` --
        but they still hit the shared rate limiter, so total time is bounded
        by ``calls x rate_limit_seconds`` either way. The async version's
        advantage is that your *other* event-loop work can interleave.
        """
        team_stats, lineups = await asyncio.gather(
            self.event_statistics(event_id),
            self.event_lineups(event_id),
        )

        event_detail: EventDetail | None = None
        incidents: Incidents | None = None
        graph: MatchGraph | None = None
        managers: EventManagers | None = None

        with contextlib.suppress(NotFoundError):
            event_detail = await self.event(event_id)
        with contextlib.suppress(NotFoundError):
            incidents = await self.event_incidents(event_id)
        with contextlib.suppress(NotFoundError):
            graph = await self.event_graph(event_id)
        with contextlib.suppress(NotFoundError):
            managers = await self.event_managers(event_id)

        async def _fetch_one(
            player_id: int, total_shots: int
        ) -> tuple[int, PlayerMatchData]:
            heatmap: Heatmap | None = None
            actions: ActionStream | None = None
            shotmap: Shotmap | None = None

            with contextlib.suppress(NotFoundError):
                heatmap = await self.player_heatmap(event_id, player_id)

            with contextlib.suppress(NotFoundError):
                actions = await self.player_actions(event_id, player_id)

            if not skip_no_shots or total_shots > 0:
                with contextlib.suppress(NotFoundError):
                    shotmap = await self.player_shotmap(event_id, player_id)

            return player_id, PlayerMatchData(
                player_id=player_id,
                heatmap=heatmap,
                actions=actions,
                shotmap=shotmap,
            )

        tasks = [
            _fetch_one(entry.player.id, entry.statistics.total_shots)
            for entry in lineups.all_players()
            if not skip_no_minutes or entry.played
        ]
        results = await asyncio.gather(*tasks) if tasks else []

        return FullMatch(
            event_id=event_id,
            team_statistics=team_stats,
            lineups=lineups,
            player_data=dict(results),
            event_detail=event_detail,
            incidents=incidents,
            graph=graph,
            managers=managers,
        )

    # ----- lifecycle -----

    async def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._http.close()

    async def __aenter__(self) -> AsyncSofascoreClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()
