"""Parser for ``/event/{id}/shotmap/player/{pid}``."""

from __future__ import annotations

from typing import Any

from tacoscore.models.shotmap import GoalMouthCoords, Shot, ShotCoords, Shotmap


def _coords_3d(raw: dict[str, Any] | None) -> ShotCoords | None:
    if not raw or "x" not in raw or "y" not in raw:
        return None
    return ShotCoords(
        x=float(raw["x"]),
        y=float(raw["y"]),
        z=float(raw.get("z", 0.0)),
    )


def _goal_mouth(raw: dict[str, Any] | None) -> GoalMouthCoords | None:
    if not raw or "y" not in raw or "z" not in raw:
        return None
    return GoalMouthCoords(
        x=float(raw.get("x", 0.0)),
        y=float(raw["y"]),
        z=float(raw["z"]),
    )


def _parse_shot(raw: dict[str, Any]) -> Shot | None:
    """Build a Shot from one shotmap entry. Returns None if essentials missing."""
    if "id" not in raw or "playerCoordinates" not in raw:
        return None
    player = raw.get("player") or {}
    goalkeeper = raw.get("goalkeeper") or {}
    coords = _coords_3d(raw["playerCoordinates"])
    if coords is None:
        return None

    return Shot(
        id=int(raw["id"]),
        player_id=int(player["id"]) if "id" in player else 0,
        goalkeeper_id=int(goalkeeper["id"]) if "id" in goalkeeper else None,
        is_home=bool(raw.get("isHome", False)),
        shot_type=str(raw.get("shotType", "")),
        goal_type=raw.get("goalType"),
        situation=raw.get("situation"),
        body_part=raw.get("bodyPart"),
        player_coords=coords,
        goal_mouth_location=raw.get("goalMouthLocation"),
        goal_mouth_coords=_goal_mouth(raw.get("goalMouthCoordinates")),
        block_coords=_coords_3d(raw.get("blockCoordinates")),
        xg=float(raw.get("xg", 0.0)),
        xgot=float(raw.get("xgot", 0.0)),
        minute=int(raw.get("time", 0)),
        added_time=raw.get("addedTime"),
        time_seconds=int(raw.get("timeSeconds", 0)),
        period_time_seconds=int(raw.get("periodTimeSeconds", 0)),
    )


def parse_shotmap(raw: dict[str, Any]) -> Shotmap:
    """Parse the shotmap response into a :class:`Shotmap`."""
    shots: list[Shot] = []
    for item in raw.get("shotmap", []) or []:
        shot = _parse_shot(item)
        if shot is not None:
            shots.append(shot)
    return Shotmap(shots=shots, raw=raw)
