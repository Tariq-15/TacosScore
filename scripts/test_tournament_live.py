#!/usr/bin/env python3
"""Live smoke test for tournament match discovery.

Requires internet and ``pip install -e .`` from the project root.

Examples:
    python scripts/test_tournament_live.py
    python scripts/test_tournament_live.py --list-rounds-only
    python scripts/test_tournament_live.py --round 1 --slug ""
"""

from __future__ import annotations

import argparse
import sys

from tacoscore import SofascoreClient
from tacoscore.exceptions import SofascoreError
from tacoscore.models.tournament import RoundList


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Live smoke test: list tournament rounds and round matches.",
    )
    parser.add_argument(
        "--tournament-id",
        type=int,
        default=16,
        help="uniqueTournament ID (default: 16 = FIFA World Cup).",
    )
    parser.add_argument(
        "--season-id",
        type=int,
        default=58210,
        help="Season ID (default: 58210 = World Cup 2026).",
    )
    parser.add_argument(
        "--round",
        type=int,
        default=6,
        help="Round number to fetch matches for (default: 6).",
    )
    parser.add_argument(
        "--slug",
        default="round-of-32",
        help="Knockout round slug (default: round-of-32). Use empty string for group stage.",
    )
    parser.add_argument(
        "--list-rounds-only",
        action="store_true",
        help="Only fetch and print rounds; skip match listing.",
    )
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=1.5,
        help="Minimum seconds between API requests (default: 1.5).",
    )
    return parser


def _print_rounds(rounds: RoundList) -> None:
    current = rounds.by_number(rounds.current_round) if rounds.current_round else None
    if current and current.name:
        print(f"Current round: {rounds.current_round} ({current.name})")
    elif rounds.current_round is not None:
        print(f"Current round: {rounds.current_round}")
    else:
        print("Current round: unknown")

    knockout = rounds.knockout_rounds()
    print(f"Rounds: {len(rounds.rounds)} total, {len(knockout)} knockout")
    print()
    for r in rounds.rounds:
        if r.is_knockout:
            print(f"  Round {r.round}: {r.name} ({r.slug})")
        else:
            print(f"  Round {r.round}: group stage")


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    slug = args.slug or None

    client = SofascoreClient(rate_limit_seconds=args.rate_limit)
    try:
        print(
            f"Fetching rounds for tournament {args.tournament_id}, "
            f"season {args.season_id}..."
        )
        rounds = client.tournament_rounds(args.tournament_id, args.season_id)
        _print_rounds(rounds)

        if args.list_rounds_only:
            print("Done — rounds listed.")
            return 0

        slug_label = slug if slug else "(no slug)"
        print(
            f"Fetching matches for round {args.round} ({slug_label})..."
        )
        matches = client.round_events(
            args.tournament_id,
            args.season_id,
            args.round,
            slug,
        )
        print()
        for match in matches.events:
            print(f"{match.event_id} | {match}")
        print()
        print(f"Done — {len(matches)} matches found.")
        return 0

    except SofascoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
