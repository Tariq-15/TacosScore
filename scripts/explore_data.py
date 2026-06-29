#!/usr/bin/env python3
"""Explore TacosScore data: typed models, raw JSON, and DataFrames.

Run from project root after ``pip install -e ".[analysis]"``:

    python scripts/explore_data.py
    python scripts/explore_data.py --event-id 12813000 --player-id 1507710
    python scripts/explore_data.py --show-raw --save-csv ./out

Every parsed model exposes the full API payload on ``.raw``.
Use ``client.get_raw(path)`` for endpoints without a typed parser.

API reference (SofascoreClient)
-------------------------------
| Method | Parameters | Returns |
|--------|------------|---------|
| get_raw | path: str | dict (unparsed JSON) |
| event_statistics | event_id: int | TeamStatistics |
| event_lineups | event_id: int | Lineups |
| player_heatmap | event_id, player_id | Heatmap |
| player_actions | event_id, player_id | ActionStream |
| player_shotmap | event_id, player_id | Shotmap |
| player_statistics | event_id, player_id | SinglePlayerStats |
| tournament_rounds | tournament_id, season_id | RoundList |
| round_events | tournament_id, season_id, round_number, slug=None | MatchList |
| season_events | tournament_id, season_id | dict[int, MatchList] |
| fetch_full_match | event_id, skip_no_minutes=True, skip_no_shots=True | FullMatch |

Common IDs (World Cup 2026): tournament_id=16, season_id=58210
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any

from tacoscore import SofascoreClient
from tacoscore._serialize import to_jsonable
from tacoscore.dataframe import (
    actions_to_dataframe,
    heatmap_to_dataframe,
    lineups_to_dataframe,
    matches_to_dataframe,
    rounds_to_dataframe,
    shotmap_to_dataframe,
    team_stats_to_dataframe,
)
from tacoscore.exceptions import SofascoreError
from tacoscore.models.tournament import MatchList

try:
    import pandas as pd

    HAS_PANDAS = True
except ImportError:
    pd = None  # type: ignore[assignment,misc]
    HAS_PANDAS = False

# --- defaults (World Cup 2026) ---
WC_TOURNAMENT_ID = 16
WC_SEASON_ID = 58210
WC_ROUND = 6
WC_ROUND_SLUG = "round-of-32"


def section(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def preview_json(label: str, data: Any, *, max_chars: int = 1200) -> None:
    """Print JSON preview (typed models or raw dicts)."""
    if dataclasses.is_dataclass(data) and not isinstance(data, type):
        payload = to_jsonable(data, include_raw=False)
    else:
        payload = data
    text = json.dumps(payload, indent=2, ensure_ascii=False, default=str)
    if len(text) > max_chars:
        text = text[:max_chars] + "\n... (truncated — use --show-raw or .raw for full data)"
    print(f"\n[{label}] typed / clean view:\n{text}")


def preview_raw(label: str, raw: dict[str, Any], *, max_chars: int = 1200) -> None:
    text = json.dumps(raw, indent=2, ensure_ascii=False, default=str)
    if len(text) > max_chars:
        text = text[:max_chars] + "\n... (truncated)"
    print(f"\n[{label}] .raw / API payload:\n{text}")


def show_dataframe(label: str, df: Any) -> None:
    if not HAS_PANDAS:
        print(f"\n[{label}] pandas not installed — pip install pandas")
        return
    print(f"\n[{label}] DataFrame ({df.shape[0]} rows x {df.shape[1]} cols):")
    with pd.option_context("display.max_columns", 12, "display.width", 120):
        print(df.head(10).to_string())


# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------


def discover_finished_match(client: SofascoreClient) -> tuple[int, int, int | None]:
    """Return (event_id, any_player_id, shooter_id_or_none) from WC Round of 32."""
    rounds = client.tournament_rounds(WC_TOURNAMENT_ID, WC_SEASON_ID)
    r32 = rounds.by_slug(WC_ROUND_SLUG)
    if r32 is None:
        raise SofascoreError("round-of-32 not found")
    matches = client.round_events(
        WC_TOURNAMENT_ID, WC_SEASON_ID, r32.round, r32.slug
    )
    finished = [m for m in matches.events if m.is_finished]
    if not finished:
        raise SofascoreError("no finished matches in round-of-32")
    event_id = finished[0].event_id
    lineups = client.event_lineups(event_id)
    player_id: int | None = None
    shooter_id: int | None = None
    for entry in lineups.all_players():
        if entry.played and entry.statistics.minutes_played > 0:
            player_id = entry.player.id
            if entry.statistics.total_shots > 0:
                shooter_id = entry.player.id
                break
    if player_id is None:
        raise SofascoreError(f"no players in event {event_id}")
    return event_id, player_id, shooter_id


# ---------------------------------------------------------------------------
# Demo runners
# ---------------------------------------------------------------------------


def demo_tournament(client: SofascoreClient, *, show_raw: bool) -> MatchList:
    section("1. tournament_rounds(tournament_id, season_id)")
    print(f"  client.tournament_rounds({WC_TOURNAMENT_ID}, {WC_SEASON_ID})")
    rounds = client.tournament_rounds(WC_TOURNAMENT_ID, WC_SEASON_ID)
    preview_json("rounds", rounds)
    if show_raw:
        preview_raw("rounds", rounds.raw)
    if HAS_PANDAS:
        show_dataframe("rounds", rounds_to_dataframe(rounds))

    section("2. round_events(tournament_id, season_id, round_number, slug=...)")
    r32 = rounds.by_slug(WC_ROUND_SLUG)
    assert r32 is not None
    print(
        f"  client.round_events({WC_TOURNAMENT_ID}, {WC_SEASON_ID}, "
        f"{r32.round}, slug={r32.slug!r})"
    )
    matches = client.round_events(
        WC_TOURNAMENT_ID, WC_SEASON_ID, r32.round, r32.slug
    )
    preview_json("matches", {"events": matches.events[:2], "count": len(matches)})
    if show_raw:
        preview_raw("matches", matches.raw)
    if HAS_PANDAS:
        show_dataframe("matches", matches_to_dataframe(matches))
    return matches


def demo_match(
    client: SofascoreClient,
    event_id: int,
    player_id: int,
    shooter_id: int | None,
    *,
    show_raw: bool,
    save_csv: Path | None,
) -> None:
    section(f"3. event_statistics(event_id={event_id})")
    stats = client.event_statistics(event_id)
    xg = stats.value("ALL", "expectedGoals")
    if xg:
        print(f"  xG: home={xg.home_value}, away={xg.away_value}")
    preview_json("team_stats", stats)
    if show_raw:
        preview_raw("team_stats", stats.raw)
    df_team = team_stats_to_dataframe(stats) if HAS_PANDAS else None
    if df_team is not None:
        show_dataframe("team_stats", df_team)

    section(f"4. event_lineups(event_id={event_id})")
    lineups = client.event_lineups(event_id)
    print(f"  {lineups.home.formation} vs {lineups.away.formation}")
    preview_json(
        "lineups (first player)",
        lineups.home.players[0] if lineups.home.players else {},
    )
    if show_raw:
        preview_raw("lineups", lineups.raw)
    df_lineups = lineups_to_dataframe(lineups) if HAS_PANDAS else None
    if df_lineups is not None:
        show_dataframe("lineups", df_lineups)

    section(f"5. player_heatmap(event_id={event_id}, player_id={player_id})")
    heatmap = client.player_heatmap(event_id, player_id)
    print(f"  touch points: {len(heatmap)}, centroid: {heatmap.centroid()}")
    preview_json("heatmap", {"points": heatmap.points[:5], "count": len(heatmap)})
    if show_raw:
        preview_raw("heatmap", heatmap.raw)
    df_hm = heatmap_to_dataframe(heatmap, player_id=player_id) if HAS_PANDAS else None
    if df_hm is not None:
        show_dataframe("heatmap", df_hm)

    section(f"6. player_actions(event_id={event_id}, player_id={player_id})")
    actions = client.player_actions(event_id, player_id)
    print(
        f"  passes={len(actions.passes)}, carries={len(actions.ball_carries)}, "
        f"key_passes={len(actions.key_passes)}"
    )
    preview_json(
        "actions (first pass)",
        actions.passes[0] if actions.passes else {},
    )
    if show_raw:
        preview_raw("actions", actions.raw)
    df_act = actions_to_dataframe(actions, player_id=player_id) if HAS_PANDAS else None
    if df_act is not None:
        show_dataframe("actions", df_act)

    section(f"7. player_statistics(event_id={event_id}, player_id={player_id})")
    pstats = client.player_statistics(event_id, player_id)
    print(f"  {pstats.player.name} rating={pstats.statistics.rating}")
    preview_json("player_statistics", pstats)
    if show_raw:
        preview_raw("player_statistics", pstats.raw)

    if shooter_id is not None:
        section(f"8. player_shotmap(event_id={event_id}, player_id={shooter_id})")
        shotmap = client.player_shotmap(event_id, shooter_id)
        print(f"  shots={len(shotmap.shots)}, total_xg={shotmap.total_xg():.3f}")
        preview_json(
            "shotmap (first shot)",
            shotmap.shots[0] if shotmap.shots else {},
        )
        if show_raw:
            preview_raw("shotmap", shotmap.raw)
        df_shots = shotmap_to_dataframe(shotmap, player_id=shooter_id) if HAS_PANDAS else None
        if df_shots is not None:
            show_dataframe("shotmap", df_shots)
    else:
        print("\n[8. player_shotmap] skipped — no player with shots in this match")

    section("9. get_raw(path) — direct API access (every field)")
    path = f"event/{event_id}/lineups"
    raw = client.get_raw(path)
    print(f"  client.get_raw({path!r})")
    preview_raw("get_raw lineups", raw, max_chars=800)

    if save_csv and HAS_PANDAS:
        save_csv.mkdir(parents=True, exist_ok=True)
        if df_lineups is not None:
            df_lineups.to_csv(save_csv / f"lineups_{event_id}.csv", index=False)
        if df_team is not None:
            df_team.to_csv(save_csv / f"team_stats_{event_id}.csv", index=False)
        if df_hm is not None:
            df_hm.to_csv(save_csv / f"heatmap_{event_id}_{player_id}.csv", index=False)
        if df_act is not None:
            df_act.to_csv(save_csv / f"actions_{event_id}_{player_id}.csv", index=False)
        print(f"\n  CSV files written to {save_csv}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Explore TacosScore data (typed + raw + DataFrame)")
    p.add_argument("--event-id", type=int, help="Match event ID (auto-discover if omitted)")
    p.add_argument("--player-id", type=int, help="Player ID for player endpoints")
    p.add_argument("--rate-limit", type=float, default=1.5)
    p.add_argument("--show-raw", action="store_true", help="Print full .raw JSON payloads")
    p.add_argument("--save-csv", type=Path, help="Export DataFrames to CSV in this folder")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not HAS_PANDAS:
        print("Tip: pip install pandas  (or pip install -e \".[analysis]\") for DataFrame views")

    client = SofascoreClient(rate_limit_seconds=args.rate_limit)
    try:
        demo_tournament(client, show_raw=args.show_raw)

        if args.event_id:
            event_id = args.event_id
            if args.player_id:
                player_id = args.player_id
                lineups = client.event_lineups(event_id)
                shooter_id = next(
                    (
                        e.player.id
                        for e in lineups.all_players()
                        if e.statistics.total_shots > 0
                    ),
                    None,
                )
            else:
                lineups = client.event_lineups(event_id)
                player_id, shooter_id = None, None
                for entry in lineups.all_players():
                    if entry.played:
                        player_id = entry.player.id
                        if entry.statistics.total_shots > 0:
                            shooter_id = entry.player.id
                            break
                if player_id is None:
                    raise SofascoreError(f"no playing players in event {event_id}")
        else:
            print("\nAuto-discovering a finished WC 2026 match...")
            event_id, player_id, shooter_id = discover_finished_match(client)

        print(f"\nUsing event_id={event_id}, player_id={player_id}, shooter_id={shooter_id}")
        demo_match(
            client,
            event_id,
            player_id,
            shooter_id,
            show_raw=args.show_raw,
            save_csv=args.save_csv,
        )

        section("Done")
        print("  Typed fields: use model attributes (e.g. lineups.home.formation)")
        print("  Raw API JSON: model.raw on every parsed object")
        print("  Unparsed API: client.get_raw('event/ID/...')")
        if HAS_PANDAS:
            print("  DataFrames: result.to_dataframe() on any model, or notebooks/tacoscore_methods.ipynb")
        return 0
    except SofascoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
