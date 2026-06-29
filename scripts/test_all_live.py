#!/usr/bin/env python3
"""Live smoke test for all tacoscore features.

Hits the real Sofascore API (via curl_cffi). Run from project root after
``pip install -e .``.

Examples:
    python scripts/test_all_live.py
    python scripts/test_all_live.py --event-id 12813000 --player-id 12345
    python scripts/test_all_live.py --skip-async --skip-cli
    python scripts/test_all_live.py --full   # includes fetch_full_match (slow)
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from dataclasses import dataclass

from tacoscore import AsyncSofascoreClient, SofascoreClient
from tacoscore.cli import main as cli_main
from tacoscore.coordinates import (
    STANDARD_PITCH_LENGTH,
    STANDARD_PITCH_WIDTH,
    system_a_to_pitch,
    system_b_to_pitch,
    to_statsbomb,
)
from tacoscore.exceptions import SofascoreError
from tacoscore.models.tournament import MatchSummary


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str = ""


def _ok(name: str, detail: str = "") -> CheckResult:
    return CheckResult(name, True, detail)


def _fail(name: str, detail: str) -> CheckResult:
    return CheckResult(name, False, detail)


def _print_result(result: CheckResult) -> None:
    mark = "PASS" if result.ok else "FAIL"
    line = f"  [{mark}] {result.name}"
    if result.detail:
        line += f" — {result.detail}"
    print(line)


def test_coordinates() -> list[CheckResult]:
    results: list[CheckResult] = []
    try:
        x, y = system_a_to_pitch(50.0, 50.0)
        if x == STANDARD_PITCH_LENGTH / 2 and y == STANDARD_PITCH_WIDTH / 2:
            results.append(_ok("coordinates.system_a_to_pitch"))
        else:
            results.append(_fail("coordinates.system_a_to_pitch", f"got ({x}, {y})"))

        sx, sy = system_b_to_pitch({"x": 10.0, "y": 50.0})
        if 0 < sx < STANDARD_PITCH_LENGTH and 0 < sy < STANDARD_PITCH_WIDTH:
            results.append(_ok("coordinates.system_b_to_pitch", f"({sx:.1f}, {sy:.1f})"))
        else:
            results.append(_fail("coordinates.system_b_to_pitch", f"got ({sx}, {sy})"))

        gx, gy = to_statsbomb(50.0, 50.0)
        if gx == 60.0 and gy == 40.0:
            results.append(_ok("coordinates.to_statsbomb"))
        else:
            results.append(_fail("coordinates.to_statsbomb", f"got ({gx}, {gy})"))
    except Exception as exc:
        results.append(_fail("coordinates", str(exc)))
    return results


def _pick_finished_match(client: SofascoreClient) -> MatchSummary:
    rounds = client.tournament_rounds(16, 58210)
    r32 = rounds.by_slug("round-of-32")
    if r32 is None:
        raise SofascoreError("Could not find round-of-32 in WC 2026 rounds")
    matches = client.round_events(16, 58210, r32.round, r32.slug)
    finished = [m for m in matches.events if m.is_finished]
    if not finished:
        raise SofascoreError("No finished matches in round-of-32")
    return finished[0]


def _pick_player_ids(client: SofascoreClient, event_id: int) -> tuple[int, int | None]:
    """Return (any_playing_player, player_with_shots_or_None)."""
    lineups = client.event_lineups(event_id)
    any_player: int | None = None
    shooter: int | None = None
    for entry in lineups.all_players():
        if not entry.played or entry.statistics.minutes_played <= 0:
            continue
        any_player = entry.player.id
        if entry.statistics.total_shots > 0:
            shooter = entry.player.id
            break
    if any_player is None:
        raise SofascoreError(f"No playing player found for event {event_id}")
    return any_player, shooter


def test_sync_client(
    client: SofascoreClient,
    event_id: int,
    player_id: int,
    shooter_id: int | None,
    *,
    full: bool,
) -> list[CheckResult]:
    results: list[CheckResult] = []

    try:
        stats = client.event_statistics(event_id)
        periods = list(stats.by_period.keys()) if hasattr(stats, "by_period") else []
        results.append(
            _ok("client.event_statistics", f"periods={periods or 'parsed'}")
        )
    except Exception as exc:
        results.append(_fail("client.event_statistics", str(exc)))

    try:
        lineups = client.event_lineups(event_id)
        results.append(
            _ok(
                "client.event_lineups",
                f"{lineups.home.formation} vs {lineups.away.formation}",
            )
        )
    except Exception as exc:
        results.append(_fail("client.event_lineups", str(exc)))

    try:
        hm = client.player_heatmap(event_id, player_id)
        results.append(_ok("client.player_heatmap", f"{len(hm)} points"))
    except Exception as exc:
        results.append(_fail("client.player_heatmap", str(exc)))

    try:
        actions = client.player_actions(event_id, player_id)
        results.append(
            _ok(
                "client.player_actions",
                f"{len(actions.passes)} passes, {len(actions.all())} actions",
            )
        )
    except Exception as exc:
        results.append(_fail("client.player_actions", str(exc)))

    if shooter_id is not None:
        try:
            shotmap = client.player_shotmap(event_id, shooter_id)
            results.append(_ok("client.player_shotmap", f"{len(shotmap.shots)} shots"))
        except Exception as exc:
            results.append(_fail("client.player_shotmap", str(exc)))
    else:
        results.append(_ok("client.player_shotmap", "skipped (no players with shots)"))

    try:
        pstats = client.player_statistics(event_id, player_id)
        rating = pstats.statistics.rating if pstats.statistics else None
        results.append(_ok("client.player_statistics", f"rating={rating}"))
    except Exception as exc:
        results.append(_fail("client.player_statistics", str(exc)))

    try:
        rounds = client.tournament_rounds(16, 58210)
        results.append(
            _ok("client.tournament_rounds", f"{len(rounds.rounds)} rounds")
        )
    except Exception as exc:
        results.append(_fail("client.tournament_rounds", str(exc)))

    try:
        r32 = rounds.by_slug("round-of-32") if rounds else None
        if r32:
            ml = client.round_events(16, 58210, r32.round, r32.slug)
            results.append(_ok("client.round_events", f"{len(ml)} matches"))
        else:
            results.append(_fail("client.round_events", "no round-of-32"))
    except Exception as exc:
        results.append(_fail("client.round_events", str(exc)))

    if full:
        try:
            match = client.fetch_full_match(event_id)
            results.append(
                _ok(
                    "client.fetch_full_match",
                    f"{len(match.player_data)} players aggregated",
                )
            )
        except Exception as exc:
            results.append(_fail("client.fetch_full_match", str(exc)))
    else:
        results.append(_ok("client.fetch_full_match", "skipped (use --full)"))

    return results


async def test_async_client(
    event_id: int,
    player_id: int,
    rate_limit: float,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    client = AsyncSofascoreClient(rate_limit_seconds=rate_limit)
    try:
        try:
            stats = await client.event_statistics(event_id)
            _ = stats.value("ALL", "ballPossession")
            results.append(_ok("async_client.event_statistics"))
        except Exception as exc:
            results.append(_fail("async_client.event_statistics", str(exc)))

        try:
            lineups = await client.event_lineups(event_id)
            results.append(
                _ok("async_client.event_lineups", lineups.home.formation)
            )
        except Exception as exc:
            results.append(_fail("async_client.event_lineups", str(exc)))

        try:
            hm = await client.player_heatmap(event_id, player_id)
            results.append(_ok("async_client.player_heatmap", f"{len(hm)} points"))
        except Exception as exc:
            results.append(_fail("async_client.player_heatmap", str(exc)))

        try:
            rounds = await client.tournament_rounds(16, 58210)
            results.append(
                _ok("async_client.tournament_rounds", f"{len(rounds.rounds)} rounds")
            )
        except Exception as exc:
            results.append(_fail("async_client.tournament_rounds", str(exc)))
    finally:
        await client.close()
    return results


def test_cli(
    event_id: int,
    player_id: int,
    shooter_id: int | None,
    rate_limit: float,
) -> list[CheckResult]:
    import os

    results: list[CheckResult] = []
    base = ["--rate-limit", str(rate_limit), "--jitter", "0", "--max-retries", "0"]

    commands: list[tuple[str, list[str]]] = [
        ("cli.event-stats", ["event-stats", str(event_id)]),
        ("cli.lineups", ["lineups", str(event_id)]),
        ("cli.heatmap", ["heatmap", str(event_id), str(player_id)]),
        ("cli.actions", ["actions", str(event_id), str(player_id)]),
        ("cli.player-stats", ["player-stats", str(event_id), str(player_id)]),
        ("cli.rounds", ["rounds", "16", "58210"]),
        (
            "cli.round-events",
            ["round-events", "16", "58210", "6", "--slug", "round-of-32"],
        ),
    ]
    if shooter_id is not None:
        commands.insert(
            4,
            ("cli.shotmap", ["shotmap", str(event_id), str(shooter_id)]),
        )
    else:
        results.append(_ok("cli.shotmap", "skipped (no players with shots)"))

    for name, cmd_args in commands:
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli_main([*base, *cmd_args])
            if code == 0 and buf.getvalue().strip():
                results.append(_ok(name))
            elif code == 0:
                results.append(_fail(name, "empty output"))
            else:
                results.append(_fail(name, f"exit code {code}"))
        except Exception as exc:
            results.append(_fail(name, str(exc)))

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "tacoscore.cli",
                *base,
                "lineups",
                str(event_id),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            json.loads(proc.stdout)
            results.append(_ok("entrypoint.tacoscore.cli"))
        else:
            results.append(
                _fail(
                    "entrypoint.tacoscore.cli",
                    proc.stderr.strip() or f"exit {proc.returncode}",
                )
            )
    except Exception as exc:
        results.append(_fail("entrypoint.tacoscore.cli", str(exc)))

    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Live smoke test for all features.")
    parser.add_argument("--event-id", type=int, help="Sofascore event ID (auto-discover if omitted).")
    parser.add_argument("--player-id", type=int, help="Player ID (auto-pick from lineups if omitted).")
    parser.add_argument("--rate-limit", type=float, default=1.5, help="Seconds between API calls.")
    parser.add_argument("--full", action="store_true", help="Run fetch_full_match (many API calls).")
    parser.add_argument("--skip-async", action="store_true", help="Skip async client checks.")
    parser.add_argument("--skip-cli", action="store_true", help="Skip CLI checks.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    all_results: list[CheckResult] = []

    print("=== Local (no API) ===")
    coord_results = test_coordinates()
    for r in coord_results:
        _print_result(r)
    all_results.extend(coord_results)

    client = SofascoreClient(rate_limit_seconds=args.rate_limit)
    try:
        if args.event_id:
            event_id = args.event_id
            print(f"\n=== Using event_id={event_id} ===")
        else:
            print("\n=== Discovering finished WC 2026 match ===")
            match = _pick_finished_match(client)
            event_id = match.event_id
            print(f"  Selected: {event_id} | {match}")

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
            print("=== Picking players from lineups ===")
            player_id, shooter_id = _pick_player_ids(client, event_id)
            print(f"  Selected player_id={player_id}")
            if shooter_id:
                print(f"  Shooter player_id={shooter_id}")

        print(f"\n=== Sync client (event={event_id}, player={player_id}) ===")
        sync_results = test_sync_client(
            client, event_id, player_id, shooter_id, full=args.full
        )
        for r in sync_results:
            _print_result(r)
        all_results.extend(sync_results)

    except SofascoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()

    if not args.skip_async:
        print("\n=== Async client ===")
        async_results = asyncio.run(
            test_async_client(event_id, player_id, args.rate_limit)
        )
        for r in async_results:
            _print_result(r)
        all_results.extend(async_results)

    if not args.skip_cli:
        print("\n=== CLI ===")
        cli_results = test_cli(event_id, player_id, shooter_id, args.rate_limit)
        for r in cli_results:
            _print_result(r)
        all_results.extend(cli_results)

    passed = sum(1 for r in all_results if r.ok)
    failed = sum(1 for r in all_results if not r.ok)
    print(f"\n=== Summary: {passed} passed, {failed} failed ===")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
