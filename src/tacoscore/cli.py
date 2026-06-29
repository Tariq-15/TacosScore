"""Command-line interface for TacosScore.

After ``pip install tacoscore``, the ``tacoscore`` command is available on PATH.

Usage:
    tacoscore fetch-match 15186861 --out match.json
    tacoscore lineups 15186861 --out lineups.json
    tacoscore shotmap 15186861 868812 --raw
    tacoscore heatmap 15186861 868812 --pretty
    tacoscore rounds 16 58210
    tacoscore round-events 16 58210 6 --slug round-of-32 --table

Common options:
    --out PATH         Write output to file instead of stdout.
    --raw              Output the original API JSON (skip parsing).
    --pretty           Pretty-print with 2-space indent.
    --rate-limit SEC   Override default rate limit (1.5s).
    --max-retries N    Override default retry count for 429 responses.
    --user-agent UA    Custom User-Agent header.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tacoscore import SofascoreClient, __version__
from tacoscore._serialize import to_jsonable
from tacoscore.exceptions import SofascoreError
from tacoscore.models.tournament import MatchList


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    """Options shared by every subcommand."""
    parser.add_argument(
        "--out",
        type=Path,
        help="Write output to this file instead of stdout.",
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Output the original API JSON, bypassing parsers.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON with 2-space indent.",
    )
    parser.add_argument(
        "--include-raw",
        action="store_true",
        help="In parsed output, also include each model's `raw` field.",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tacoscore",
        description="TacosScore — football analytics from Sofascore.",
    )
    parser.add_argument(
        "--version", action="version", version=f"TacosScore {__version__}"
    )

    # Global client options
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=1.5,
        help="Minimum seconds between requests (default: 1.5).",
    )
    parser.add_argument(
        "--jitter",
        type=float,
        default=0.5,
        help="Random jitter added to rate limit, in seconds (default: 0.5).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Number of 429 retries with exponential backoff (default: 3).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="Per-request timeout in seconds (default: 30).",
    )
    parser.add_argument(
        "--user-agent",
        help="Custom User-Agent header.",
    )

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # event
    p_event = sub.add_parser("event", help="Match metadata (venue, referee, score).")
    p_event.add_argument("event_id", type=int)
    _add_common_args(p_event)

    # incidents
    p_incidents = sub.add_parser("incidents", help="Match timeline (goals, cards, subs).")
    p_incidents.add_argument("event_id", type=int)
    _add_common_args(p_incidents)

    # graph
    p_graph = sub.add_parser("graph", help="Attack momentum graph.")
    p_graph.add_argument("event_id", type=int)
    _add_common_args(p_graph)

    # managers
    p_managers = sub.add_parser("managers", help="Managers for both teams.")
    p_managers.add_argument("event_id", type=int)
    _add_common_args(p_managers)

    # event-stats
    p_stats = sub.add_parser(
        "event-stats", help="Team statistics for one match (all periods)."
    )
    p_stats.add_argument("event_id", type=int)
    _add_common_args(p_stats)

    # lineups
    p_lineups = sub.add_parser(
        "lineups", help="Lineups and per-player match statistics."
    )
    p_lineups.add_argument("event_id", type=int)
    _add_common_args(p_lineups)

    # heatmap
    p_heatmap = sub.add_parser("heatmap", help="Touch heatmap for one player.")
    p_heatmap.add_argument("event_id", type=int)
    p_heatmap.add_argument("player_id", type=int)
    _add_common_args(p_heatmap)

    # actions
    p_actions = sub.add_parser(
        "actions",
        help="Per-player action stream (passes, dribbles, defensive, carries).",
    )
    p_actions.add_argument("event_id", type=int)
    p_actions.add_argument("player_id", type=int)
    _add_common_args(p_actions)

    # shotmap
    p_shotmap = sub.add_parser("shotmap", help="Shot map for one player.")
    p_shotmap.add_argument("event_id", type=int)
    p_shotmap.add_argument("player_id", type=int)
    _add_common_args(p_shotmap)

    # player-stats
    p_player_stats = sub.add_parser(
        "player-stats", help="Single-player match statistics."
    )
    p_player_stats.add_argument("event_id", type=int)
    p_player_stats.add_argument("player_id", type=int)
    _add_common_args(p_player_stats)

    # fetch-match
    p_full = sub.add_parser(
        "fetch-match",
        help="Fetch all endpoints for a match in dependency order (slow!).",
    )
    p_full.add_argument("event_id", type=int)
    p_full.add_argument(
        "--include-bench",
        action="store_true",
        help="Fetch heatmap/actions/shotmap for players with 0 minutes too.",
    )
    p_full.add_argument(
        "--fetch-empty-shotmaps",
        action="store_true",
        help="Fetch shotmaps even for players who took 0 shots.",
    )
    _add_common_args(p_full)

    # rounds
    p_rounds = sub.add_parser(
        "rounds",
        help="List all rounds in a tournament season.",
    )
    p_rounds.add_argument("tournament_id", type=int)
    p_rounds.add_argument("season_id", type=int)
    _add_common_args(p_rounds)

    # round-events
    p_round_events = sub.add_parser(
        "round-events",
        help="List matches in a specific tournament round.",
    )
    p_round_events.add_argument("tournament_id", type=int)
    p_round_events.add_argument("season_id", type=int)
    p_round_events.add_argument("round_number", type=int)
    p_round_events.add_argument(
        "--slug",
        help="Knockout round slug (e.g. round-of-32). Omit for group-stage rounds.",
    )
    p_round_events.add_argument(
        "--table",
        action="store_true",
        help="Print one match per line with event_id instead of JSON.",
    )
    _add_common_args(p_round_events)

    # standings
    p_standings = sub.add_parser("standings", help="League table for a season.")
    p_standings.add_argument("tournament_id", type=int)
    p_standings.add_argument("season_id", type=int)
    p_standings.add_argument(
        "--type",
        dest="table_type",
        default="total",
        help="Table type: total, home, or away (default: total).",
    )
    _add_common_args(p_standings)

    # team
    p_team = sub.add_parser("team", help="Team profile.")
    p_team.add_argument("team_id", type=int)
    _add_common_args(p_team)

    # player
    p_player = sub.add_parser("player", help="Player profile.")
    p_player.add_argument("player_id", type=int)
    _add_common_args(p_player)

    # player-season-stats
    p_pss = sub.add_parser(
        "player-season-stats", help="Season aggregate stats for a player."
    )
    p_pss.add_argument("player_id", type=int)
    p_pss.add_argument("tournament_id", type=int)
    p_pss.add_argument("season_id", type=int)
    _add_common_args(p_pss)

    # team-events
    p_team_events = sub.add_parser("team-events", help="Recent fixtures for a team.")
    p_team_events.add_argument("team_id", type=int)
    p_team_events.add_argument("--page", type=int, default=0)
    _add_common_args(p_team_events)

    return parser


def _print_stdout(text: str) -> None:
    """Write UTF-8 text to stdout (Windows cp1252 consoles may raise otherwise)."""
    try:
        print(text)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.write(b"\n")


def _write_table(matches: MatchList, args: argparse.Namespace) -> None:
    """Print a human-readable match listing with event IDs."""
    lines = [f"{m.event_id} | {m}" for m in matches.events]
    text = "\n".join(lines)
    if args.out:
        args.out.write_text(text + ("\n" if lines else ""), encoding="utf-8")
        print(f"Wrote {args.out} ({len(lines)} matches)", file=sys.stderr)
    else:
        _print_stdout(text)


def _write(payload: Any, args: argparse.Namespace) -> None:
    """Serialize ``payload`` to JSON and write to file or stdout."""
    indent = 2 if args.pretty else None
    text = json.dumps(payload, indent=indent, ensure_ascii=False, default=str)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Wrote {args.out} ({len(text):,} bytes)", file=sys.stderr)
    else:
        _print_stdout(text)


def _serialize(model: Any, args: argparse.Namespace) -> Any:
    """Convert a parsed model to a JSON-compatible dict, honoring ``--include-raw``."""
    return to_jsonable(model, include_raw=args.include_raw)


def _dispatch(args: argparse.Namespace) -> int:
    client = SofascoreClient(
        rate_limit_seconds=args.rate_limit,
        rate_jitter_seconds=args.jitter,
        timeout=args.timeout,
        max_retries=args.max_retries,
        user_agent=args.user_agent,
    )

    try:
        if args.command == "event":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}")
            else:
                payload = _serialize(client.event(args.event_id), args)

        elif args.command == "incidents":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}/incidents")
            else:
                payload = _serialize(client.event_incidents(args.event_id), args)

        elif args.command == "graph":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}/graph")
            else:
                payload = _serialize(client.event_graph(args.event_id), args)

        elif args.command == "managers":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}/managers")
            else:
                payload = _serialize(client.event_managers(args.event_id), args)

        elif args.command == "event-stats":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}/statistics")
            else:
                payload = _serialize(client.event_statistics(args.event_id), args)

        elif args.command == "lineups":
            if args.raw:
                payload = client.get_raw(f"event/{args.event_id}/lineups")
            else:
                payload = _serialize(client.event_lineups(args.event_id), args)

        elif args.command == "heatmap":
            if args.raw:
                payload = client.get_raw(
                    f"event/{args.event_id}/player/{args.player_id}/heatmap"
                )
            else:
                payload = _serialize(
                    client.player_heatmap(args.event_id, args.player_id), args
                )

        elif args.command == "actions":
            if args.raw:
                payload = client.get_raw(
                    f"event/{args.event_id}/player/{args.player_id}/rating-breakdown"
                )
            else:
                payload = _serialize(
                    client.player_actions(args.event_id, args.player_id), args
                )

        elif args.command == "shotmap":
            if args.raw:
                payload = client.get_raw(
                    f"event/{args.event_id}/shotmap/player/{args.player_id}"
                )
            else:
                payload = _serialize(
                    client.player_shotmap(args.event_id, args.player_id), args
                )

        elif args.command == "player-stats":
            if args.raw:
                payload = client.get_raw(
                    f"event/{args.event_id}/player/{args.player_id}/statistics"
                )
            else:
                payload = _serialize(
                    client.player_statistics(args.event_id, args.player_id), args
                )

        elif args.command == "fetch-match":
            if args.raw:
                print(
                    "Error: --raw is not supported with fetch-match "
                    "(aggregates multiple endpoints).",
                    file=sys.stderr,
                )
                return 2
            match = client.fetch_full_match(
                args.event_id,
                skip_no_minutes=not args.include_bench,
                skip_no_shots=not args.fetch_empty_shotmaps,
            )
            payload = _serialize(match, args)

        elif args.command == "rounds":
            if args.raw:
                payload = client.get_raw(
                    f"unique-tournament/{args.tournament_id}/season/{args.season_id}/rounds"
                )
            else:
                payload = _serialize(
                    client.tournament_rounds(args.tournament_id, args.season_id), args
                )

        elif args.command == "round-events":
            if args.table and args.raw:
                print(
                    "Error: --table and --raw cannot be used together.",
                    file=sys.stderr,
                )
                return 2
            if args.raw:
                if args.slug:
                    path = (
                        f"unique-tournament/{args.tournament_id}/season/{args.season_id}"
                        f"/events/round/{args.round_number}/slug/{args.slug}"
                    )
                else:
                    path = (
                        f"unique-tournament/{args.tournament_id}/season/{args.season_id}"
                        f"/events/round/{args.round_number}"
                    )
                payload = client.get_raw(path)
            else:
                match_list = client.round_events(
                    args.tournament_id,
                    args.season_id,
                    args.round_number,
                    args.slug,
                )
                if args.table:
                    _write_table(match_list, args)
                    return 0
                payload = _serialize(match_list, args)

        elif args.command == "standings":
            if args.raw:
                payload = client.get_raw(
                    f"unique-tournament/{args.tournament_id}/season/{args.season_id}"
                    f"/standings/{args.table_type}"
                )
            else:
                payload = _serialize(
                    client.tournament_standings(
                        args.tournament_id, args.season_id, args.table_type
                    ),
                    args,
                )

        elif args.command == "team":
            if args.raw:
                payload = client.get_raw(f"team/{args.team_id}")
            else:
                payload = _serialize(client.team(args.team_id), args)

        elif args.command == "player":
            if args.raw:
                payload = client.get_raw(f"player/{args.player_id}")
            else:
                payload = _serialize(client.player(args.player_id), args)

        elif args.command == "player-season-stats":
            if args.raw:
                payload = client.get_raw(
                    f"player/{args.player_id}/unique-tournament/{args.tournament_id}"
                    f"/season/{args.season_id}/statistics/overall"
                )
            else:
                payload = _serialize(
                    client.player_season_statistics(
                        args.player_id, args.tournament_id, args.season_id
                    ),
                    args,
                )

        elif args.command == "team-events":
            if args.raw:
                payload = client.get_raw(
                    f"team/{args.team_id}/events/last/{args.page}"
                )
            else:
                payload = _serialize(
                    client.team_events(args.team_id, args.page), args
                )

        else:  # pragma: no cover -- argparse enforces required subcommand
            print(f"Unknown command: {args.command}", file=sys.stderr)
            return 2

        _write(payload, args)
        return 0

    except SofascoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    return _dispatch(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
