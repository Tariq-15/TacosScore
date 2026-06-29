"""Parser for ``GET event/{id}``."""

from __future__ import annotations

from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.match_detail import EventDetail, EventManagers, Manager, Referee, Venue
from tacoscore.parsers.tournament import parse_match_summary


def _parse_venue(raw: Any) -> Venue | None:
    if not isinstance(raw, dict) or not raw:
        return None
    city_raw = raw.get("city") or {}
    city_name = city_raw.get("name") if isinstance(city_raw, dict) else None
    country_raw = raw.get("country") or {}
    country_name = country_raw.get("name") if isinstance(country_raw, dict) else None
    coords = raw.get("venueCoordinates") or {}
    return Venue(
        id=raw.get("id"),
        name=raw.get("name"),
        city=city_name,
        country=country_name,
        capacity=raw.get("capacity"),
        latitude=coords.get("latitude") if isinstance(coords, dict) else None,
        longitude=coords.get("longitude") if isinstance(coords, dict) else None,
    )


def _parse_referee(raw: Any) -> Referee | None:
    if not isinstance(raw, dict) or not raw:
        return None
    country_raw = raw.get("country") or {}
    return Referee(
        id=raw.get("id"),
        name=raw.get("name"),
        country=country_raw.get("name") if isinstance(country_raw, dict) else None,
    )


def _parse_manager(raw: Any) -> Manager | None:
    if not isinstance(raw, dict) or not raw:
        return None
    return Manager(
        id=raw.get("id"),
        name=raw.get("name"),
        short_name=raw.get("shortName"),
    )


def parse_event_detail(raw: dict[str, Any]) -> EventDetail:
    """Parse a ``GET event/{id}`` response."""
    event = raw.get("event")
    if not isinstance(event, dict):
        raise ParseError("Event JSON missing 'event' key", payload=raw)

    summary = parse_match_summary(event)
    if summary is None:
        raise ParseError("Event JSON missing required match fields", payload=raw)

    home_mgr = _parse_manager((event.get("homeTeam") or {}).get("manager"))
    away_mgr = _parse_manager((event.get("awayTeam") or {}).get("manager"))

    return EventDetail(
        summary=summary,
        attendance=event.get("attendance"),
        venue=_parse_venue(event.get("venue")),
        referee=_parse_referee(event.get("referee")),
        home_manager=home_mgr,
        away_manager=away_mgr,
        raw=raw,
    )


def parse_event_managers(raw: dict[str, Any]) -> EventManagers:
    """Parse ``GET event/{id}/managers``."""
    return EventManagers(
        home=_parse_manager(raw.get("homeManager")),
        away=_parse_manager(raw.get("awayManager")),
        raw=raw,
    )
