"""Parser for tournament standings."""

from __future__ import annotations

from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.standings import StandingRow, Standings, StandingsTable


def _parse_row(raw: dict[str, Any]) -> StandingRow | None:
    team_raw = raw.get("team")
    if not isinstance(team_raw, dict) or "id" not in team_raw:
        return None
    gf = int(raw.get("scoresFor", 0) or 0)
    ga = int(raw.get("scoresAgainst", 0) or 0)
    promotion = raw.get("promotion") or {}
    return StandingRow(
        position=int(raw.get("position", 0)),
        team_id=int(team_raw["id"]),
        team_name=str(team_raw.get("name", "")),
        played=int(raw.get("matches", 0) or 0),
        wins=int(raw.get("wins", 0) or 0),
        draws=int(raw.get("draws", 0) or 0),
        losses=int(raw.get("losses", 0) or 0),
        goals_for=gf,
        goals_against=ga,
        points=int(raw.get("points", 0) or 0),
        goal_difference=gf - ga,
        promotion_text=promotion.get("text") if isinstance(promotion, dict) else None,
        raw=raw,
    )


def parse_standings(raw: dict[str, Any]) -> Standings:
    """Parse ``unique-tournament/{id}/season/{id}/standings/{type}``."""
    if "standings" not in raw:
        raise ParseError("Standings JSON missing 'standings' key", payload=raw)

    tables: list[StandingsTable] = []
    for table_raw in raw.get("standings", []) or []:
        if not isinstance(table_raw, dict):
            continue
        rows: list[StandingRow] = []
        for row_raw in table_raw.get("rows", []) or []:
            if isinstance(row_raw, dict):
                row = _parse_row(row_raw)
                if row is not None:
                    rows.append(row)
        tables.append(
            StandingsTable(
                table_id=table_raw.get("id"),
                table_type=table_raw.get("type"),
                name=table_raw.get("name"),
                rows=rows,
            )
        )
    return Standings(tables=tables, raw=raw)
