"""Attack momentum / pressure graph models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GraphPoint:
    """One minute's momentum value (positive = home pressure)."""

    minute: float
    value: int


@dataclass
class MatchGraph:
    """Minute-by-minute attack momentum from ``GET event/{id}/graph``."""

    points: list[GraphPoint] = field(default_factory=list)
    period_time: int | None = None
    period_count: int | None = None
    overtime_length: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def to_dataframe(self) -> Any:
        from tacoscore.dataframe import graph_to_dataframe

        return graph_to_dataframe(self)
