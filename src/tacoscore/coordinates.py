"""Coordinate-system conversions for Sofascore data.

Sofascore uses two different 0-100 grids:

- **System A** -- heatmap and rating-breakdown coordinates. ``x`` is
  longitudinal (0 = own goal line, 100 = opposition goal line). ``y`` is
  lateral (0 / 100 = touchlines).
- **System B** -- shotmap coordinates. ``x`` is the distance from the
  opposition goal line, so ``x=3`` is a tap-in. ``y`` is lateral.

These functions project both systems onto standard pitch dimensions
(105 x 68 m by default, or any FIFA-legal size) and onto third-party grids
such as StatsBomb's 120 x 80.
"""

from __future__ import annotations

from collections.abc import Mapping

# Standard FIFA pitch dimensions (metres)
STANDARD_PITCH_LENGTH = 105.0
STANDARD_PITCH_WIDTH = 68.0

# StatsBomb pitch dimensions
STATSBOMB_LENGTH = 120.0
STATSBOMB_WIDTH = 80.0


def system_a_to_pitch(
    x: float,
    y: float,
    length: float = STANDARD_PITCH_LENGTH,
    width: float = STANDARD_PITCH_WIDTH,
) -> tuple[float, float]:
    """Project System A (heatmap, rating-breakdown) to standard pitch.

    Args:
        x: Sofascore ``x`` value in [0, 100].
        y: Sofascore ``y`` value in [0, 100].
        length: Pitch length in metres.
        width: Pitch width in metres.

    Returns:
        ``(pitch_x, pitch_y)`` in metres.
    """
    return (x * length / 100.0, y * width / 100.0)


def system_b_to_pitch(
    player_coords: Mapping[str, float],
    attack_right: bool = True,
    length: float = STANDARD_PITCH_LENGTH,
    width: float = STANDARD_PITCH_WIDTH,
) -> tuple[float, float]:
    """Project System B (shotmap) ``playerCoordinates`` to standard pitch.

    System B places ``x = 0`` on the opposition goal line. To plot on a full
    pitch view we need to know which way the team is attacking.

    Args:
        player_coords: Mapping with ``x`` and ``y`` keys (``z`` ignored).
        attack_right: If True, the attacking team shoots toward the right
            goal in the rendered view; flip otherwise.
        length: Pitch length in metres.
        width: Pitch width in metres.

    Returns:
        ``(pitch_x, pitch_y)`` in metres.
    """
    x = float(player_coords["x"])
    y = float(player_coords["y"])
    pitch_x = length - (x * length / 100.0) if attack_right else x * length / 100.0
    pitch_y = y * width / 100.0
    return (pitch_x, pitch_y)


def to_statsbomb(x: float, y: float) -> tuple[float, float]:
    """Convert System A coordinates to StatsBomb pitch (120 x 80).

    Useful when overlaying Sofascore data on visualizations built against
    StatsBomb's coordinate convention.
    """
    return (x * STATSBOMB_LENGTH / 100.0, y * STATSBOMB_WIDTH / 100.0)


def to_normalized_attack(
    x: float,
    y: float,
    is_home: bool,
    home_attacks_left_to_right: bool = True,
) -> tuple[float, float]:
    """Normalize coordinates so x = 100 is always 'facing opposition goal'.

    Sofascore's System A is already attack-oriented per team, but if you are
    mixing both teams' data on a single canvas you need a unified orientation.
    This flips one side so positive x always points toward the goal being
    attacked.

    Args:
        x: System A x in [0, 100].
        y: System A y in [0, 100].
        is_home: Whether the player is on the home team.
        home_attacks_left_to_right: Convention for the home team. If True,
            home attacks toward x = 100; away then attacks toward x = 0 and
            is mirrored.

    Returns:
        Coordinates with ``x = 100`` consistently meaning 'opposition goal'.
    """
    if is_home == home_attacks_left_to_right:
        return (x, y)
    return (100.0 - x, 100.0 - y)
