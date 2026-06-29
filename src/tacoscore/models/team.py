"""Team bio model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Team:
    """A team or national side.

    Attributes:
        id: Sofascore team ID — stable foreign key.
        name: Display name.
        short_name: Optional shorthand.
        name_code: 3-character team code (e.g. ``"BRA"``).
        is_national: True for national teams.
        ranking: FIFA / league ranking (optional).
        raw: Original JSON dict.
    """

    id: int
    name: str
    short_name: str | None = None
    name_code: str | None = None
    is_national: bool = False
    ranking: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)
