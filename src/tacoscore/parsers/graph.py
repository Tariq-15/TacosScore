"""Parser for ``GET event/{id}/graph``."""

from __future__ import annotations

from typing import Any

from tacoscore.models.graph import GraphPoint, MatchGraph


def parse_match_graph(raw: dict[str, Any]) -> MatchGraph:
    """Parse attack momentum graph data."""
    points: list[GraphPoint] = []
    for item in raw.get("graphPoints", []) or []:
        if isinstance(item, dict) and "minute" in item and "value" in item:
            points.append(
                GraphPoint(minute=float(item["minute"]), value=int(item["value"]))
            )
    return MatchGraph(
        points=points,
        period_time=raw.get("periodTime"),
        period_count=raw.get("periodCount"),
        overtime_length=raw.get("overtimeLength"),
        raw=raw,
    )
