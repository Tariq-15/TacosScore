"""Parser for ``/event/{id}/player/{pid}/heatmap``."""

from __future__ import annotations

from typing import Any

from tacoscore.models.heatmap import Heatmap, HeatmapPoint


def parse_heatmap(raw: dict[str, Any]) -> Heatmap:
    """Parse the heatmap response into a :class:`Heatmap`."""
    points: list[HeatmapPoint] = []
    for item in raw.get("heatmap", []) or []:
        if not isinstance(item, dict):
            continue
        x = item.get("x")
        y = item.get("y")
        if x is None or y is None:
            continue
        points.append(HeatmapPoint(x=float(x), y=float(y)))
    return Heatmap(points=points, raw=raw)
