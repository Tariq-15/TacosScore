"""Action stream models for a single player.

Sourced from the ``/rating-breakdown`` endpoint, which returns every on-ball
event with start/end pitch coordinates on the 0-100 System A grid.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Action:
    """A single on-ball event.

    Attributes:
        action_type: One of ``"pass"``, ``"dribble"``, ``"ball-recovery"``,
            ``"tackle"``, ``"ball-carry"``.
        start_x: x-coordinate where the action began (0-100).
        start_y: y-coordinate where the action began (0-100).
        end_x: x-coordinate where the ball ended up. Present on passes and
            ball-carries; ``None`` on dribbles and defensive actions.
        end_y: y-coordinate where the ball ended up.
        outcome: True if the action succeeded. False if it failed
            (Sofascore omits ``outcome`` from failed actions -- the parser
            normalizes this to ``False``).
        is_keypass: True if the pass directly created a shot.
        is_home: Whether the player is on the home team.
    """

    action_type: str
    start_x: float
    start_y: float
    end_x: float | None = None
    end_y: float | None = None
    outcome: bool = False
    is_keypass: bool = False
    is_home: bool = False


@dataclass
class ActionStream:
    """All actions for one player in one match, grouped by category."""

    passes: list[Action] = field(default_factory=list)
    dribbles: list[Action] = field(default_factory=list)
    defensive: list[Action] = field(default_factory=list)
    ball_carries: list[Action] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def all(self) -> list[Action]:
        """Flatten all action categories into a single list."""
        return [*self.passes, *self.dribbles, *self.defensive, *self.ball_carries]

    @property
    def successful_passes(self) -> list[Action]:
        return [a for a in self.passes if a.outcome]

    @property
    def key_passes(self) -> list[Action]:
        return [a for a in self.passes if a.is_keypass]

    def progressive_carries(self, threshold: float = 10.0) -> list[Action]:
        """Ball carries that progressed at least ``threshold`` units forward.

        Sofascore's System A coordinates are already attack-oriented per
        team (x = 100 always means the goal being attacked), so the
        threshold compares ``end_x - start_x`` directly.

        Default threshold of 10 corresponds to roughly 10.5 metres on a
        standard pitch (using the 0-100 grid).
        """
        out: list[Action] = []
        for a in self.ball_carries:
            if a.end_x is None:
                continue
            if a.end_x - a.start_x >= threshold:
                out.append(a)
        return out

    def to_dataframe(self, *, player_id: int | None = None) -> Any:
        """Export all actions to a pandas DataFrame."""
        from tacoscore.dataframe import actions_to_dataframe

        return actions_to_dataframe(self, player_id=player_id)
