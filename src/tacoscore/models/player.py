"""Player bio model — global player information independent of any match."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from tacoscore.models.common import Country, MarketValue


@dataclass
class Player:
    """A football player's bio.

    Attributes:
        id: Sofascore player ID. **Primary key**, stable across endpoints.
        name: Full display name.
        first_name: Given name (optional — sometimes missing).
        last_name: Surname (optional — sometimes missing).
        short_name: Display shorthand (e.g. ``"Vinícius Jr."``).
        position: Career position — ``G`` / ``D`` / ``M`` / ``F``.
        jersey_number: Career squad number (the match-specific shirt lives
            on :class:`~tacoscore.models.lineups.LineupEntry`).
        height_cm: Height in centimetres.
        date_of_birth: From the ``dateOfBirthTimestamp`` field.
        country: Nationality.
        market_value: Transfermarkt-style valuation (optional).
        raw: The original JSON dict — useful when Sofascore adds new fields.
    """

    id: int
    name: str
    first_name: str | None = None
    last_name: str | None = None
    short_name: str | None = None
    position: str | None = None
    jersey_number: str | None = None
    height_cm: int | None = None
    date_of_birth: date | None = None
    country: Country | None = None
    market_value: MarketValue | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def age_at(self, ref: date) -> int | None:
        """Return age in completed years as of ``ref`` date, or None if DOB unknown."""
        if self.date_of_birth is None:
            return None
        dob = self.date_of_birth
        years = ref.year - dob.year
        if (ref.month, ref.day) < (dob.month, dob.day):
            years -= 1
        return years
