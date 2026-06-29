"""Shared lightweight models referenced from other models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Country:
    """Player or team nationality.

    Note:
        Sofascore uses non-standard codes for some nations (e.g. Scotland is
        ``SX`` / ``SCO``, not ISO). Maintain your own ISO mapping if needed.
    """

    alpha2: str
    alpha3: str
    name: str


@dataclass(frozen=True)
class Sport:
    """Sport identifier (always football in this library)."""

    id: int
    name: str
    slug: str


@dataclass(frozen=True)
class MarketValue:
    """A money amount with its currency."""

    value: int
    currency: str


@dataclass
class WithRaw:
    """Mixin: every model retains the original JSON dict it was parsed from.

    Useful when Sofascore adds undocumented fields — they remain available
    via ``model.raw`` even if the typed model doesn't expose them yet.
    """

    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)
