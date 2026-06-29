"""TacosScore — football analytics from Sofascore.

Public API surface — import from here for everything you'll typically need.
"""

from tacoscore.async_client import AsyncSofascoreClient
from tacoscore.client import SofascoreClient
from tacoscore.dataframe import (
    actions_to_dataframe,
    graph_to_dataframe,
    heatmap_to_dataframe,
    incidents_to_dataframe,
    lineups_to_dataframe,
    matches_to_dataframe,
    player_stats_to_dataframe,
    rounds_to_dataframe,
    season_player_stats_to_dataframe,
    shotmap_to_dataframe,
    standings_to_dataframe,
    team_stats_to_dataframe,
)
from tacoscore.exceptions import (
    APIError,
    NotFoundError,
    ParseError,
    RateLimitError,
    SofascoreError,
)
from tacoscore.models.actions import Action, ActionStream
from tacoscore.models.common import Country, Sport
from tacoscore.models.event import FullMatch, PlayerMatchData
from tacoscore.models.graph import GraphPoint, MatchGraph
from tacoscore.models.heatmap import Heatmap, HeatmapPoint
from tacoscore.models.incidents import Incident, Incidents
from tacoscore.models.lineups import LineupEntry, Lineups, LineupSide
from tacoscore.models.match_detail import EventDetail, EventManagers, Manager, Referee, Venue
from tacoscore.models.player import Player
from tacoscore.models.profile import PlayerProfile, SeasonPlayerStatistics, TeamProfile
from tacoscore.models.shotmap import Shot, Shotmap
from tacoscore.models.standings import StandingRow, Standings, StandingsTable
from tacoscore.models.statistics import (
    PlayerStats,
    SinglePlayerStats,
    TeamStatistics,
    TeamStatValue,
)
from tacoscore.models.team import Team
from tacoscore.models.tournament import (
    MatchList,
    MatchScore,
    MatchSummary,
    Round,
    RoundList,
)

__version__ = "0.1.0"

__all__ = [  # noqa: RUF022 -- grouped by category for readability
    # Client
    "SofascoreClient",
    "AsyncSofascoreClient",
    # Exceptions
    "SofascoreError",
    "APIError",
    "RateLimitError",
    "NotFoundError",
    "ParseError",
    # Models
    "Action",
    "ActionStream",
    "Country",
    "EventDetail",
    "EventManagers",
    "FullMatch",
    "GraphPoint",
    "Heatmap",
    "HeatmapPoint",
    "Incident",
    "Incidents",
    "LineupEntry",
    "Lineups",
    "LineupSide",
    "Manager",
    "MatchGraph",
    "MatchList",
    "MatchScore",
    "MatchSummary",
    "Player",
    "PlayerMatchData",
    "PlayerProfile",
    "PlayerStats",
    "Referee",
    "Round",
    "RoundList",
    "SeasonPlayerStatistics",
    "Shot",
    "Shotmap",
    "SinglePlayerStats",
    "Sport",
    "StandingRow",
    "Standings",
    "StandingsTable",
    "Team",
    "TeamProfile",
    "TeamStatistics",
    "TeamStatValue",
    "Venue",
    # DataFrame export (requires pandas)
    "actions_to_dataframe",
    "graph_to_dataframe",
    "heatmap_to_dataframe",
    "incidents_to_dataframe",
    "lineups_to_dataframe",
    "matches_to_dataframe",
    "player_stats_to_dataframe",
    "rounds_to_dataframe",
    "season_player_stats_to_dataframe",
    "shotmap_to_dataframe",
    "standings_to_dataframe",
    "team_stats_to_dataframe",
    # Meta
    "__version__",
]
