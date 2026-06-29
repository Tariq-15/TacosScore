"""Parser for ``GET event/{id}/incidents``."""

from __future__ import annotations

from typing import Any

from tacoscore.models.incidents import Incident, Incidents


def _player_id_name(raw: Any) -> tuple[int | None, str | None]:
    if not isinstance(raw, dict):
        return None, None
    return raw.get("id"), raw.get("name") or raw.get("shortName")


def _parse_incident(raw: dict[str, Any]) -> Incident:
    player_id, player_name = _player_id_name(raw.get("player"))
    assist_id, assist_name = _player_id_name(raw.get("assist1"))
    pin_id, pin_name = _player_id_name(raw.get("playerIn"))
    pout_id, pout_name = _player_id_name(raw.get("playerOut"))

    return Incident(
        id=raw.get("id"),
        incident_type=str(raw.get("incidentType", "")),
        incident_class=raw.get("incidentClass"),
        time=raw.get("time"),
        added_time=raw.get("addedTime"),
        is_home=raw.get("isHome"),
        player_id=player_id,
        player_name=player_name,
        assist_player_id=assist_id,
        assist_player_name=assist_name,
        player_in_id=pin_id,
        player_in_name=pin_name,
        player_out_id=pout_id,
        player_out_name=pout_name,
        home_score=raw.get("homeScore"),
        away_score=raw.get("awayScore"),
        text=raw.get("text"),
        raw=raw,
    )


def parse_incidents(raw: dict[str, Any]) -> Incidents:
    """Parse a match incidents response."""
    items: list[Incident] = []
    for item in raw.get("incidents", []) or []:
        if isinstance(item, dict):
            items.append(_parse_incident(item))
    return Incidents(items=items, raw=raw)
