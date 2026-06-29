"""Shotmap models -- individual shots with xG, xGOT, body part, situation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GoalMouthCoords:
    """Continuous coordinates on the goal frame.

    ``x`` is always 0 (on the goal line); ``y`` is lateral; ``z`` is height
    above ground. All in the 0-100 System B convention.
    """

    x: float
    y: float
    z: float


@dataclass(frozen=True)
class ShotCoords:
    """3D coordinates of where a shot was taken (System B)."""

    x: float
    y: float
    z: float


@dataclass(frozen=True)
class Shot:
    """A single shot.

    Attributes:
        id: Unique shot ID across all matches.
        player_id: Sofascore ID of the shooter.
        goalkeeper_id: Sofascore ID of the keeper facing the shot.
        is_home: Whether the shooter is on the home team.
        shot_type: ``"goal"`` / ``"save"`` / ``"miss"`` / ``"block"`` / ``"post"``.
        goal_type: Only on goals -- ``"regular"`` / ``"penalty"`` / ``"own"``.
        situation: How the chance arose (``"assisted"``, ``"fast-break"``,
            ``"regular"``, ``"set-piece"``, ``"corner"``, ``"free-kick"``,
            ``"penalty"``).
        body_part: ``"left-foot"`` / ``"right-foot"`` / ``"head"`` / ``"other"``.
        player_coords: Where the shot was taken (System B).
        goal_mouth_location: Discrete zone (``"low-left"``, ``"high-centre"``,
            ``"close-left"``, etc.).
        goal_mouth_coords: Continuous position on the goal frame.
        block_coords: Where the shot was blocked or saved. Present only on
            ``shot_type`` of ``"block"`` and ``"save"``.
        xg: Expected goals -- pre-shot quality based on location and context.
        xgot: Expected goals on target -- post-shot quality. Zero for
            off-target shots.
        minute: Match minute (90 + ``added_time``).
        added_time: Stoppage-time minutes. ``None`` if not in stoppage time.
        time_seconds: Absolute seconds from kickoff -- best for precise timing.
        period_time_seconds: Seconds since start of the current half.
    """

    id: int
    player_id: int
    goalkeeper_id: int | None
    is_home: bool
    shot_type: str
    goal_type: str | None
    situation: str | None
    body_part: str | None
    player_coords: ShotCoords
    goal_mouth_location: str | None
    goal_mouth_coords: GoalMouthCoords | None
    block_coords: ShotCoords | None
    xg: float
    xgot: float
    minute: int
    added_time: int | None
    time_seconds: int
    period_time_seconds: int

    @property
    def is_goal(self) -> bool:
        return self.shot_type == "goal"

    @property
    def is_on_target(self) -> bool:
        """On-target shots: goals plus saves."""
        return self.shot_type in {"goal", "save"}

    @property
    def post_shot_quality_delta(self) -> float:
        """Difference between xGOT and xG.

        Positive means the shot was better placed than the average shot from
        that location; negative means tamer than average.
        """
        return self.xgot - self.xg


@dataclass
class Shotmap:
    """All shots taken by one player in one match."""

    shots: list[Shot] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def __len__(self) -> int:
        return len(self.shots)

    def __iter__(self):  # type: ignore[no-untyped-def]
        return iter(self.shots)

    def chronological(self) -> list[Shot]:
        """Return shots ordered earliest first (the API returns reverse)."""
        return sorted(self.shots, key=lambda s: s.time_seconds)

    @property
    def goals(self) -> list[Shot]:
        return [s for s in self.shots if s.is_goal]

    @property
    def on_target(self) -> list[Shot]:
        return [s for s in self.shots if s.is_on_target]

    def total_xg(self) -> float:
        return sum(s.xg for s in self.shots)

    def total_xgot(self) -> float:
        return sum(s.xgot for s in self.shots)

    def to_dataframe(self, *, player_id: int | None = None) -> Any:
        """Export shots to a pandas DataFrame."""
        from tacoscore.dataframe import shotmap_to_dataframe

        return shotmap_to_dataframe(self, player_id=player_id)
