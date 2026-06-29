"""Heatmap models -- touch positions on the 0-100 pitch grid."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class HeatmapPoint:
    """A single touch coordinate on the System A pitch grid."""

    x: float
    y: float


@dataclass
class Heatmap:
    """All touch points for one player in one match."""

    points: list[HeatmapPoint] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def __len__(self) -> int:
        return len(self.points)

    def __iter__(self):  # type: ignore[no-untyped-def]
        return iter(self.points)

    def centroid(self) -> tuple[float, float] | None:
        """Return the mean (x, y) position. None if the heatmap is empty."""
        if not self.points:
            return None
        n = len(self.points)
        return (
            sum(p.x for p in self.points) / n,
            sum(p.y for p in self.points) / n,
        )

    def bounding_box(self) -> tuple[float, float, float, float] | None:
        """Return ``(min_x, min_y, max_x, max_y)``. None if the heatmap is empty."""
        if not self.points:
            return None
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))

    def to_dataframe(self, *, player_id: int | None = None) -> Any:
        """Export touch points to a pandas DataFrame."""
        from tacoscore.dataframe import heatmap_to_dataframe

        return heatmap_to_dataframe(self, player_id=player_id)
