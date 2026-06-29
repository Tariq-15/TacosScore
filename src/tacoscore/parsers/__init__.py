"""Pure functions that turn raw Sofascore JSON dicts into typed models.

Parsers are intentionally defensive: missing fields default to zero or None
rather than raising, because Sofascore omits zero-value entries from its
responses.
"""

from tacoscore.parsers.actions import parse_action_stream
from tacoscore.parsers.common import parse_country, parse_player_bio, parse_team
from tacoscore.parsers.graph import parse_match_graph
from tacoscore.parsers.heatmap import parse_heatmap
from tacoscore.parsers.incidents import parse_incidents
from tacoscore.parsers.lineups import parse_lineups
from tacoscore.parsers.match_detail import parse_event_detail, parse_event_managers
from tacoscore.parsers.profile import (
    parse_player_profile,
    parse_season_player_statistics,
    parse_team_profile,
)
from tacoscore.parsers.shotmap import parse_shotmap
from tacoscore.parsers.standings import parse_standings
from tacoscore.parsers.statistics import (
    parse_player_stats,
    parse_single_player_stats,
    parse_team_statistics,
)
from tacoscore.parsers.tournament import parse_match_list, parse_match_summary, parse_round_list

__all__ = [
    "parse_action_stream",
    "parse_country",
    "parse_event_detail",
    "parse_event_managers",
    "parse_heatmap",
    "parse_incidents",
    "parse_lineups",
    "parse_match_graph",
    "parse_match_list",
    "parse_match_summary",
    "parse_player_bio",
    "parse_player_profile",
    "parse_player_stats",
    "parse_round_list",
    "parse_season_player_statistics",
    "parse_shotmap",
    "parse_single_player_stats",
    "parse_standings",
    "parse_team",
    "parse_team_profile",
    "parse_team_statistics",
]
