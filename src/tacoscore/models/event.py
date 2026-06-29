"""Event-level container models.

These bundle per-player and per-team data returned by
:meth:`SofascoreClient.fetch_full_match` into one structure for convenience.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tacoscore.models.actions import ActionStream
from tacoscore.models.graph import MatchGraph
from tacoscore.models.heatmap import Heatmap
from tacoscore.models.incidents import Incidents
from tacoscore.models.lineups import Lineups
from tacoscore.models.match_detail import EventDetail, EventManagers
from tacoscore.models.shotmap import Shotmap
from tacoscore.models.statistics import TeamStatistics


@dataclass
class PlayerMatchData:
    """All per-player extractions for one match.

    Any of the fields may be ``None`` if the corresponding endpoint was
    skipped (for example, ``shotmap`` is skipped when the player took zero
    shots, and all three are skipped when ``minutes_played == 0``).
    """

    player_id: int
    heatmap: Heatmap | None = None
    actions: ActionStream | None = None
    shotmap: Shotmap | None = None


@dataclass
class FullMatch:
    """Aggregated extraction returned by ``client.fetch_full_match``."""

    event_id: int
    team_statistics: TeamStatistics
    lineups: Lineups
    player_data: dict[int, PlayerMatchData] = field(default_factory=dict)
    event_detail: EventDetail | None = None
    incidents: Incidents | None = None
    graph: MatchGraph | None = None
    managers: EventManagers | None = None
    raw_extras: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)
