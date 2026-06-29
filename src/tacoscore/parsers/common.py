"""Parsers for shared models (Country, Player, Team)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.common import Country, MarketValue
from tacoscore.models.player import Player
from tacoscore.models.team import Team


def parse_country(raw: dict[str, Any] | None) -> Country | None:
    """Build a :class:`Country` from the nested ``country`` object."""
    if not raw:
        return None
    return Country(
        alpha2=raw.get("alpha2", ""),
        alpha3=raw.get("alpha3", ""),
        name=raw.get("name", ""),
    )


def _parse_dob(timestamp: int | None) -> date | None:
    if timestamp is None:
        return None
    try:
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
    except (OSError, OverflowError, ValueError):
        return None


def _parse_market_value(raw: dict[str, Any] | None) -> MarketValue | None:
    if not raw:
        return None
    value = raw.get("value")
    currency = raw.get("currency")
    if value is None or currency is None:
        return None
    return MarketValue(value=int(value), currency=str(currency))


def parse_player_bio(raw: dict[str, Any]) -> Player:
    """Parse a ``player{}`` JSON object into a :class:`Player`.

    Raises:
        ParseError: If the ``id`` or ``name`` field is missing.
    """
    if "id" not in raw or "name" not in raw:
        raise ParseError("Player JSON missing required 'id' or 'name'", payload=raw)
    return Player(
        id=int(raw["id"]),
        name=str(raw["name"]),
        first_name=raw.get("firstName"),
        last_name=raw.get("lastName"),
        short_name=raw.get("shortName"),
        position=raw.get("position"),
        jersey_number=raw.get("jerseyNumber"),
        height_cm=raw.get("height"),
        date_of_birth=_parse_dob(raw.get("dateOfBirthTimestamp")),
        country=parse_country(raw.get("country")),
        market_value=_parse_market_value(raw.get("proposedMarketValueRaw")),
        raw=raw,
    )


def parse_team(raw: dict[str, Any]) -> Team:
    """Parse a ``team{}`` JSON object into a :class:`Team`.

    Raises:
        ParseError: If ``id`` or ``name`` is missing.
    """
    if "id" not in raw or "name" not in raw:
        raise ParseError("Team JSON missing required 'id' or 'name'", payload=raw)
    return Team(
        id=int(raw["id"]),
        name=str(raw["name"]),
        short_name=raw.get("shortName"),
        name_code=raw.get("nameCode"),
        is_national=bool(raw.get("national", False)),
        ranking=raw.get("ranking"),
        raw=raw,
    )
