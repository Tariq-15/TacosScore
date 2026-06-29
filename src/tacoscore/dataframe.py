"""Convert parsed Sofascore models to pandas DataFrames.

Requires the optional ``analysis`` extra::

    pip install tacoscore[analysis]

Every model also exposes :meth:`~tacoscore.models.lineups.Lineups.to_dataframe`
as a convenience wrapper around these functions.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any

from tacoscore.models.actions import Action, ActionStream
from tacoscore.models.heatmap import Heatmap
from tacoscore.models.lineups import Lineups
from tacoscore.models.shotmap import GoalMouthCoords, Shot, ShotCoords, Shotmap
from tacoscore.models.statistics import SinglePlayerStats, TeamStatistics
from tacoscore.models.tournament import MatchList, RoundList

if TYPE_CHECKING:
    from pandas import DataFrame

from tacoscore.models.graph import MatchGraph
from tacoscore.models.incidents import Incidents
from tacoscore.models.profile import SeasonPlayerStatistics
from tacoscore.models.standings import Standings


def _require_pandas() -> Any:
    try:
        import pandas as pd
    except ImportError as exc:
        raise ImportError(
            "pandas is required for DataFrame export. "
            'Install with: pip install "tacoscore[analysis]"'
        ) from exc
    return pd


def _xyz_columns(
    prefix: str,
    coords: ShotCoords | GoalMouthCoords | None,
) -> dict[str, float | None]:
    """Flatten a coordinate dataclass into ``{prefix}_x``, ``_y``, ``_z`` columns."""
    if coords is None:
        return {f"{prefix}_x": None, f"{prefix}_y": None, f"{prefix}_z": None}
    return {f"{prefix}_x": coords.x, f"{prefix}_y": coords.y, f"{prefix}_z": coords.z}


def lineups_to_dataframe(lineups: Lineups) -> DataFrame:
    """One row per player; ``player_id`` is the first column."""
    pd = _require_pandas()
    rows: list[dict[str, Any]] = []
    for side_name, side in [("home", lineups.home), ("away", lineups.away)]:
        for entry in side.players:
            row: dict[str, Any] = {
                "player_id": entry.player.id,
                "player_name": entry.player.name,
                "position_match": entry.position_match,
                "shirt_number": entry.shirt_number,
                "is_substitute": entry.is_substitute,
                "is_captain": entry.is_captain,
                "side": side_name,
                "formation": side.formation,
            }
            row.update(dataclasses.asdict(entry.statistics))
            rows.append(row)
    return pd.DataFrame(rows)


def _team_stat_display_lookup(raw: dict[str, Any]) -> dict[tuple[str, str], dict[str, str | None]]:
    lookup: dict[tuple[str, str], dict[str, str | None]] = {}
    for period_entry in raw.get("statistics", []):
        period = period_entry.get("period")
        if not isinstance(period, str):
            continue
        for group in period_entry.get("groups", []):
            for item in group.get("statisticsItems", []):
                key = item.get("key")
                if not isinstance(key, str):
                    continue
                lookup[(period, key)] = {
                    "stat_name": item.get("name"),
                    "home_display": item.get("home"),
                    "away_display": item.get("away"),
                }
    return lookup


def team_stats_to_dataframe(stats: TeamStatistics) -> DataFrame:
    """Long format: one row per (period, stat_key).

    ``home_total`` / ``away_total`` are only set for ratio stats from the API.
    """
    pd = _require_pandas()
    display = _team_stat_display_lookup(stats.raw)
    rows = []
    for period, keys in stats.by_period.items():
        for key, val in keys.items():
            labels = display.get((period, key), {})
            is_ratio = val.home_total is not None or val.away_total is not None
            rows.append(
                {
                    "period": period,
                    "stat_key": key,
                    "stat_name": labels.get("stat_name"),
                    "home_display": labels.get("home_display"),
                    "away_display": labels.get("away_display"),
                    "home_value": val.home_value,
                    "away_value": val.away_value,
                    "home_total": val.home_total,
                    "away_total": val.away_total,
                    "is_ratio": is_ratio,
                }
            )
    return pd.DataFrame(rows)


def player_stats_to_dataframe(stats: SinglePlayerStats) -> DataFrame:
    """One row for a single player's match statistics."""
    pd = _require_pandas()
    row: dict[str, Any] = {
        "player_id": stats.player.id,
        "player_name": stats.player.name,
        "team_id": stats.team.id,
        "team_name": stats.team.name,
        "position_match": stats.position_match,
    }
    row.update(dataclasses.asdict(stats.statistics))
    return pd.DataFrame([row])


def heatmap_to_dataframe(heatmap: Heatmap, *, player_id: int | None = None) -> DataFrame:
    pd = _require_pandas()
    rows = [{"player_id": player_id, "x": p.x, "y": p.y} for p in heatmap.points]
    return pd.DataFrame(rows)


def actions_to_dataframe(actions: ActionStream, *, player_id: int | None = None) -> DataFrame:
    pd = _require_pandas()
    rows = []
    for action in actions.all():
        rows.append(_action_row(action, player_id))
    return pd.DataFrame(rows)


def _action_row(action: Action, player_id: int | None) -> dict[str, Any]:
    return {
        "player_id": player_id,
        "action_type": action.action_type,
        "start_x": action.start_x,
        "start_y": action.start_y,
        "end_x": action.end_x,
        "end_y": action.end_y,
        "outcome": action.outcome,
        "is_keypass": action.is_keypass,
        "is_home": action.is_home,
    }


def shotmap_to_dataframe(shotmap: Shotmap, *, player_id: int | None = None) -> DataFrame:
    pd = _require_pandas()
    rows = [_shot_row(shot, player_id) for shot in shotmap.shots]
    return pd.DataFrame(rows)


def _shot_row(shot: Shot, player_id: int | None) -> dict[str, Any]:
    row: dict[str, Any] = {
        "player_id": player_id or shot.player_id,
        "id": shot.id,
        "goalkeeper_id": shot.goalkeeper_id,
        "is_home": shot.is_home,
        "shot_type": shot.shot_type,
        "goal_type": shot.goal_type,
        "situation": shot.situation,
        "body_part": shot.body_part,
        "goal_mouth_location": shot.goal_mouth_location,
        "xg": shot.xg,
        "xgot": shot.xgot,
        "minute": shot.minute,
        "added_time": shot.added_time,
        "time_seconds": shot.time_seconds,
        "period_time_seconds": shot.period_time_seconds,
    }
    row.update(_xyz_columns("player", shot.player_coords))
    row.update(_xyz_columns("goal_mouth", shot.goal_mouth_coords))
    row.update(_xyz_columns("block", shot.block_coords))
    return row


def matches_to_dataframe(matches: MatchList) -> DataFrame:
    pd = _require_pandas()
    rows = []
    for m in matches.events:
        rows.append(
            {
                "event_id": m.event_id,
                "home_team": m.home_team.name,
                "away_team": m.away_team.name,
                "score": m.display_score,
                "status": m.status_description,
                "start": m.start_timestamp.isoformat(),
                "round_name": m.round_name,
                "has_xg": m.has_xg,
                "has_player_statistics": m.has_player_statistics,
            }
        )
    return pd.DataFrame(rows)


def rounds_to_dataframe(rounds: RoundList) -> DataFrame:
    pd = _require_pandas()
    return pd.DataFrame(
        [
            {
                "round": r.round,
                "name": r.name,
                "slug": r.slug,
                "is_knockout": r.is_knockout,
                "current_round": rounds.current_round,
            }
            for r in rounds.rounds
        ]
    )


def incidents_to_dataframe(incidents: Incidents) -> DataFrame:
    """One row per timeline incident."""
    pd = _require_pandas()
    rows = [
        {
            "incident_id": i.id,
            "incident_type": i.incident_type,
            "incident_class": i.incident_class,
            "minute": i.time,
            "added_time": i.added_time,
            "is_home": i.is_home,
            "player_id": i.player_id,
            "player_name": i.player_name,
            "assist_player_id": i.assist_player_id,
            "assist_player_name": i.assist_player_name,
            "player_in_id": i.player_in_id,
            "player_in_name": i.player_in_name,
            "player_out_id": i.player_out_id,
            "player_out_name": i.player_out_name,
            "home_score": i.home_score,
            "away_score": i.away_score,
            "text": i.text,
        }
        for i in incidents.items
    ]
    return pd.DataFrame(rows)


def graph_to_dataframe(graph: MatchGraph) -> DataFrame:
    """One row per minute in the attack momentum graph."""
    pd = _require_pandas()
    return pd.DataFrame(
        [{"minute": p.minute, "value": p.value} for p in graph.points]
    )


def standings_to_dataframe(standings: Standings) -> DataFrame:
    """One row per team per standings table."""
    pd = _require_pandas()
    rows = []
    for table in standings.tables:
        for row in table.rows:
            rows.append(
                {
                    "table_id": table.table_id,
                    "table_type": table.table_type,
                    "table_name": table.name,
                    "position": row.position,
                    "team_id": row.team_id,
                    "team_name": row.team_name,
                    "played": row.played,
                    "wins": row.wins,
                    "draws": row.draws,
                    "losses": row.losses,
                    "goals_for": row.goals_for,
                    "goals_against": row.goals_against,
                    "goal_difference": row.goal_difference,
                    "points": row.points,
                    "promotion_text": row.promotion_text,
                }
            )
    return pd.DataFrame(rows)


def season_player_stats_to_dataframe(stats: SeasonPlayerStatistics) -> DataFrame:
    """One row with all season aggregate stat fields."""
    pd = _require_pandas()
    row: dict[str, Any] = {"player_id": stats.player_id}
    row.update(stats.statistics)
    return pd.DataFrame([row])


__all__ = [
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
]
