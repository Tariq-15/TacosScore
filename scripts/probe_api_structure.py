"""Probe Sofascore API endpoints and print JSON top-level structure."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Allow running without install
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tacoscore import SofascoreClient

EVENT_ID = 12813000
TOURNAMENT_ID = 16
SEASON_ID = 58210
TEAM_ID = 4736
PLAYER_ID = 886223
SPORT = 1
DATE = "2026-06-28"
QUERY = "brazil"

ENDPOINTS: list[tuple[str, str]] = [
    ("search", f"search/all?q={QUERY}"),
    ("sport", "sport"),
    ("sport_categories", f"sport/{SPORT}/categories"),
    ("scheduled_events", f"sport/{SPORT}/scheduled-events/{DATE}"),
    ("live_events", f"sport/{SPORT}/events/live"),
    ("category", "category/1468"),
    ("category_tournaments", "category/1468/tournaments"),
    ("unique_tournament", f"unique-tournament/{TOURNAMENT_ID}"),
    ("tournament_seasons", f"unique-tournament/{TOURNAMENT_ID}/seasons"),
    ("featured_events", f"unique-tournament/{TOURNAMENT_ID}/featured-events"),
    ("season_events", f"unique-tournament/{TOURNAMENT_ID}/season/{SEASON_ID}/events"),
    ("standings_total", f"unique-tournament/{TOURNAMENT_ID}/season/{SEASON_ID}/standings/total"),
    ("season_statistics", f"unique-tournament/{TOURNAMENT_ID}/season/{SEASON_ID}/statistics"),
    ("top_players", f"unique-tournament/{TOURNAMENT_ID}/season/{SEASON_ID}/top-players"),
    ("top_scorers", f"unique-tournament/{TOURNAMENT_ID}/season/{SEASON_ID}/top-scorers"),
    ("event", f"event/{EVENT_ID}"),
    ("event_statistics", f"event/{EVENT_ID}/statistics"),
    ("event_incidents", f"event/{EVENT_ID}/incidents"),
    ("event_lineups", f"event/{EVENT_ID}/lineups"),
    ("event_player_statistics", f"event/{EVENT_ID}/player-statistics"),
    ("event_graph", f"event/{EVENT_ID}/graph"),
    ("event_shotmap", f"event/{EVENT_ID}/shotmap"),
    ("event_heatmap", f"event/{EVENT_ID}/heatmap"),
    ("event_timeline", f"event/{EVENT_ID}/timeline"),
    ("event_h2h", f"event/{EVENT_ID}/h2h"),
    ("event_votes", f"event/{EVENT_ID}/votes"),
    ("event_odds", f"event/{EVENT_ID}/odds/1/all"),
    ("event_probabilities", f"event/{EVENT_ID}/probabilities"),
    ("event_ratings", f"event/{EVENT_ID}/ratings"),
    ("event_tv", f"event/{EVENT_ID}/tv-channels"),
    ("event_highlights", f"event/{EVENT_ID}/highlights"),
    ("event_news", f"event/{EVENT_ID}/news"),
    ("event_comments", f"event/{EVENT_ID}/comments"),
    ("event_media", f"event/{EVENT_ID}/media"),
    ("team", f"team/{TEAM_ID}"),
    ("team_players", f"team/{TEAM_ID}/players"),
    ("team_statistics", f"team/{TEAM_ID}/statistics"),
    ("team_form", f"team/{TEAM_ID}/form"),
    ("team_rankings", f"team/{TEAM_ID}/rankings"),
    ("team_transfers", f"team/{TEAM_ID}/transfers"),
    ("team_events_last", f"team/{TEAM_ID}/events/last/0"),
    ("team_events_next", f"team/{TEAM_ID}/events/next/0"),
    ("player", f"player/{PLAYER_ID}"),
    ("player_statistics", f"player/{PLAYER_ID}/statistics"),
    ("player_career", f"player/{PLAYER_ID}/career"),
    ("player_events_last", f"player/{PLAYER_ID}/events/last/0"),
    ("player_transfer_history", f"player/{PLAYER_ID}/transfer-history"),
    ("player_attributes", f"player/{PLAYER_ID}/attributes"),
    ("rankings", "rankings"),
]


def _type_name(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        if not v:
            return "list[]"
        return f"list[{_type_name(v[0])}]"
    if isinstance(v, dict):
        return "object"
    return type(v).__name__


def _sample_keys(obj: Any, depth: int = 0, max_depth: int = 2) -> Any:
    if depth >= max_depth:
        return _type_name(obj)
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in list(obj.items())[:25]:
            out[k] = _sample_keys(v, depth + 1, max_depth)
        if len(obj) > 25:
            out["..."] = f"+{len(obj) - 25} more keys"
        return out
    if isinstance(obj, list) and obj:
        return [_sample_keys(obj[0], depth + 1, max_depth)]
    return _type_name(obj)


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "docs" / "api_probe"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {}

    client = SofascoreClient(rate_limit_seconds=0.8, rate_jitter_seconds=0.2)
    try:
        for name, path in ENDPOINTS:
            try:
                raw = client.get_raw(path)
                summary[name] = {
                    "path": path,
                    "status": "ok",
                    "top_keys": list(raw.keys()) if isinstance(raw, dict) else _type_name(raw),
                    "schema_sample": _sample_keys(raw, max_depth=3),
                }
                (out_dir / f"{name}.json").write_text(
                    json.dumps(raw, indent=2)[:500_000], encoding="utf-8"
                )
                print(f"OK  {name}")
            except Exception as exc:
                summary[name] = {"path": path, "status": "error", "error": str(exc)}
                print(f"ERR {name}: {exc}")
    finally:
        client.close()

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nWrote {out_dir}")


if __name__ == "__main__":
    main()
