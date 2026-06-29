"""Statistics models — both team-level and player-level.

Sofascore omits zero-value fields, so all stat fields default to 0 (or 0.0
for float stats). Treat missing fields as zero, not null.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tacoscore.models.player import Player
from tacoscore.models.team import Team


@dataclass
class PlayerStats:
    """The full ~60-field statistics block for one player in one match.

    Field grouping follows the categories used in the reference documentation
    (passing, shooting, dribbling, duels, defending, fouls, goalkeeping,
    physical, ball-carries, engagement, rating). All values default to zero
    because Sofascore omits zero counters from its JSON.

    The ``raw`` dict holds the original payload so any field not surfaced
    here is still accessible.
    """

    # Passing
    total_pass: int = 0
    accurate_pass: int = 0
    total_long_balls: int = 0
    accurate_long_balls: int = 0
    total_cross: int = 0
    accurate_cross: int = 0
    accurate_own_half_passes: int = 0
    total_own_half_passes: int = 0
    accurate_opposition_half_passes: int = 0
    total_opposition_half_passes: int = 0
    key_pass: int = 0
    goal_assist: int = 0
    expected_assists: float = 0.0

    # Shooting
    total_shots: int = 0
    shot_off_target: int = 0
    on_target_scoring_attempt: int = 0
    blocked_scoring_attempt: int = 0
    goals: int = 0
    big_chance_created: int = 0
    big_chance_missed: int = 0
    expected_goals: float = 0.0
    expected_goals_on_target: float = 0.0

    # Dribbling and ball control
    total_contest: int = 0
    won_contest: int = 0
    dispossessed: int = 0
    unsuccessful_touch: int = 0

    # Duels
    duel_won: int = 0
    duel_lost: int = 0
    aerial_won: int = 0
    aerial_lost: int = 0
    challenge_lost: int = 0

    # Defending
    total_tackle: int = 0
    won_tackle: int = 0
    total_clearance: int = 0
    outfielder_block: int = 0
    interception_won: int = 0
    ball_recovery: int = 0
    clearance_off_line: int = 0
    last_man_tackle: int = 0
    error_lead_to_a_shot: int = 0
    error_lead_to_a_goal: int = 0

    # Fouls and discipline
    fouls: int = 0
    was_fouled: int = 0
    total_offside: int = 0

    # Goalkeeping (GK only)
    saves: int = 0
    saved_shots_from_inside_the_box: int = 0
    good_high_claim: int = 0
    punches: int = 0
    goals_prevented: float = 0.0
    keeper_save_value: float = 0.0

    # Physical / sprint metrics
    top_speed: float = 0.0
    kilometers_covered: float = 0.0
    number_of_sprints: int = 0
    meters_covered_running_km: float = 0.0
    meters_covered_high_speed_running_km: float = 0.0
    meters_covered_sprinting_km: float = 0.0

    # Ball carries
    total_ball_carries_distance: float = 0.0
    ball_carries_count: int = 0
    total_progression: float = 0.0
    best_ball_carry_progression: float = 0.0
    total_progressive_ball_carries_distance: float = 0.0
    progressive_ball_carries_count: int = 0

    # Engagement
    touches: int = 0
    minutes_played: int = 0
    possession_lost_ctrl: int = 0

    # Rating
    rating: float = 0.0
    rating_original: float = 0.0
    rating_alternative: float = 0.0
    shot_value_normalized: float = 0.0
    pass_value_normalized: float = 0.0
    dribble_value_normalized: float = 0.0
    defensive_value_normalized: float = 0.0
    goalkeeper_value_normalized: float = 0.0

    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass(frozen=True)
class TeamStatValue:
    """A single team statistic with optional ratio denominator.

    ``home_total`` and ``away_total`` are populated only when the stat is a
    ratio (e.g. completed passes out of attempted).
    """

    home_value: float
    away_value: float
    home_total: float | None = None
    away_total: float | None = None


@dataclass
class TeamStatistics:
    """Team-level statistics for one match, indexed by (period, stat_key).

    Periods are ``"ALL"``, ``"1ST"``, ``"2ND"``. Stat keys are Sofascore's
    machine names (camelCase) — use these rather than the localized display
    labels.
    """

    by_period: dict[str, dict[str, TeamStatValue]] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def value(self, period: str, key: str) -> TeamStatValue | None:
        """Look up a stat value, or return None if the period/key is missing."""
        return self.by_period.get(period, {}).get(key)

    def keys(self, period: str = "ALL") -> list[str]:
        """Return all stat keys available in the given period."""
        return list(self.by_period.get(period, {}).keys())

    def to_dataframe(self) -> Any:
        """Export team statistics to a long-format pandas DataFrame."""
        from tacoscore.dataframe import team_stats_to_dataframe

        return team_stats_to_dataframe(self)


@dataclass
class SinglePlayerStats:
    """Container returned by :meth:`SofascoreClient.player_statistics`.

    Mostly redundant with :class:`~tacoscore.models.lineups.Lineups` for full
    teams — useful when you only need one player without parsing the lineup.
    """

    player: Player
    team: Team
    statistics: PlayerStats
    position_match: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def to_dataframe(self) -> Any:
        """Export this player's statistics to a one-row pandas DataFrame."""
        from tacoscore.dataframe import player_stats_to_dataframe

        return player_stats_to_dataframe(self)
