"""Tests for the coordinate-conversion utilities."""

from __future__ import annotations

import pytest

from tacoscore.coordinates import (
    STANDARD_PITCH_LENGTH,
    STANDARD_PITCH_WIDTH,
    STATSBOMB_LENGTH,
    STATSBOMB_WIDTH,
    system_a_to_pitch,
    system_b_to_pitch,
    to_normalized_attack,
    to_statsbomb,
)


class TestSystemAToPitch:
    def test_origin(self) -> None:
        assert system_a_to_pitch(0, 0) == (0.0, 0.0)

    def test_opposite_corner(self) -> None:
        x, y = system_a_to_pitch(100, 100)
        assert x == pytest.approx(STANDARD_PITCH_LENGTH)
        assert y == pytest.approx(STANDARD_PITCH_WIDTH)

    def test_centre(self) -> None:
        x, y = system_a_to_pitch(50, 50)
        assert x == pytest.approx(STANDARD_PITCH_LENGTH / 2)
        assert y == pytest.approx(STANDARD_PITCH_WIDTH / 2)

    def test_custom_dimensions(self) -> None:
        x, y = system_a_to_pitch(50, 50, length=100.0, width=64.0)
        assert x == pytest.approx(50.0)
        assert y == pytest.approx(32.0)


class TestSystemBToPitch:
    def test_attack_right_goal_line(self) -> None:
        # x=0 in System B is the opposition goal line; attacking right
        # means that goal is at pitch_x = length
        x, _ = system_b_to_pitch({"x": 0, "y": 50}, attack_right=True)
        assert x == pytest.approx(STANDARD_PITCH_LENGTH)

    def test_attack_right_far_from_goal(self) -> None:
        # x=100 in System B is at the opposite touchline-distance —
        # the team's own goal area on a right-attacking view
        x, _ = system_b_to_pitch({"x": 100, "y": 50}, attack_right=True)
        assert x == pytest.approx(0.0)

    def test_attack_left_mirrored(self) -> None:
        x, _ = system_b_to_pitch({"x": 0, "y": 50}, attack_right=False)
        assert x == pytest.approx(0.0)

    def test_ignores_z(self) -> None:
        # z field shouldn't affect 2D projection
        a = system_b_to_pitch({"x": 10, "y": 50, "z": 5})
        b = system_b_to_pitch({"x": 10, "y": 50, "z": 0})
        assert a == b


class TestStatsbomb:
    def test_corner(self) -> None:
        assert to_statsbomb(100, 100) == pytest.approx(
            (STATSBOMB_LENGTH, STATSBOMB_WIDTH)
        )

    def test_origin(self) -> None:
        assert to_statsbomb(0, 0) == (0.0, 0.0)


class TestNormalizedAttack:
    def test_home_unchanged_when_attacking_right(self) -> None:
        assert to_normalized_attack(
            70, 80, is_home=True, home_attacks_left_to_right=True
        ) == (70, 80)

    def test_away_flipped_when_home_attacks_right(self) -> None:
        x, y = to_normalized_attack(
            70, 80, is_home=False, home_attacks_left_to_right=True
        )
        assert x == 30.0
        assert y == 20.0
