"""Parser for ``/event/{id}/player/{pid}/rating-breakdown``."""

from __future__ import annotations

from typing import Any

from tacoscore.models.actions import Action, ActionStream


def _parse_action(raw: dict[str, Any], default_type: str) -> Action | None:
    """Build an Action from one item in any of the four buckets.

    Returns ``None`` if the item is missing the required start coordinates,
    which keeps the parser tolerant of partial Sofascore payloads.
    """
    player_coords = raw.get("playerCoordinates") or {}
    if "x" not in player_coords or "y" not in player_coords:
        return None
    end_coords = raw.get("passEndCoordinates")
    end_x: float | None = None
    end_y: float | None = None
    if isinstance(end_coords, dict) and "x" in end_coords and "y" in end_coords:
        end_x = float(end_coords["x"])
        end_y = float(end_coords["y"])
    return Action(
        action_type=raw.get("eventActionType") or default_type,
        start_x=float(player_coords["x"]),
        start_y=float(player_coords["y"]),
        end_x=end_x,
        end_y=end_y,
        outcome=bool(raw.get("outcome", False)),
        is_keypass=bool(raw.get("keypass", False)),
        is_home=bool(raw.get("isHome", False)),
    )


def parse_action_stream(raw: dict[str, Any]) -> ActionStream:
    """Parse the rating-breakdown response into an :class:`ActionStream`."""

    def _bucket(key: str, default_type: str) -> list[Action]:
        out: list[Action] = []
        for item in raw.get(key, []) or []:
            action = _parse_action(item, default_type)
            if action is not None:
                out.append(action)
        return out

    return ActionStream(
        passes=_bucket("passes", "pass"),
        dribbles=_bucket("dribbles", "dribble"),
        defensive=_bucket("defensive", "ball-recovery"),
        ball_carries=_bucket("ball-carries", "ball-carry"),
        raw=raw,
    )
