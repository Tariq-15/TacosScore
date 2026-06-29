"""Tests for the CLI."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from tacoscore.cli import main

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://www.sofascore.com/api/v1"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def fast_args() -> list[str]:
    """CLI args that disable rate limiting for fast tests."""
    return ["--rate-limit", "0", "--jitter", "0", "--max-retries", "0"]


@respx.mock
def test_heatmap_to_stdout(fast_args: list[str], capsys: pytest.CaptureFixture) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )

    exit_code = main([*fast_args, "heatmap", "15186861", "868812"])
    assert exit_code == 0

    captured = capsys.readouterr()
    output = json.loads(captured.out)
    assert "points" in output
    assert len(output["points"]) == 6


@respx.mock
def test_heatmap_raw_passthrough(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    """--raw should output the original API JSON, not the parsed model."""
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )

    exit_code = main([*fast_args, "heatmap", "15186861", "868812", "--raw"])
    assert exit_code == 0

    captured = capsys.readouterr()
    output = json.loads(captured.out)
    # Raw output has the original "heatmap" key, not "points"
    assert "heatmap" in output
    assert output["heatmap"][0] == {"x": 63, "y": 91}


@respx.mock
def test_writes_to_file(
    fast_args: list[str], tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )
    out_file = tmp_path / "heatmap.json"

    exit_code = main(
        [*fast_args, "heatmap", "15186861", "868812", "--out", str(out_file)]
    )
    assert exit_code == 0
    assert out_file.exists()

    data = json.loads(out_file.read_text())
    assert "points" in data

    # Status message goes to stderr, not stdout
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Wrote" in captured.err


@respx.mock
def test_pretty_print(fast_args: list[str], capsys: pytest.CaptureFixture) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )

    exit_code = main([*fast_args, "heatmap", "15186861", "868812", "--pretty"])
    assert exit_code == 0

    captured = capsys.readouterr()
    # Pretty-printed JSON has newlines
    assert "\n" in captured.out
    # And indentation
    assert "  " in captured.out


@respx.mock
def test_include_raw(fast_args: list[str], capsys: pytest.CaptureFixture) -> None:
    """--include-raw keeps the model's raw attribute in output."""
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )

    exit_code = main(
        [*fast_args, "heatmap", "15186861", "868812", "--include-raw"]
    )
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert "raw" in output  # The Heatmap model's raw field was preserved


@respx.mock
def test_404_returns_nonzero_exit(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    respx.get(f"{BASE}/event/99/lineups").mock(
        return_value=httpx.Response(404, text="Not found")
    )

    exit_code = main([*fast_args, "lineups", "99"])
    assert exit_code == 1

    captured = capsys.readouterr()
    assert "Error" in captured.err


@respx.mock
def test_lineups_command(fast_args: list[str], capsys: pytest.CaptureFixture) -> None:
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_load("lineups_minimal.json"))
    )

    exit_code = main([*fast_args, "lineups", "15186861"])
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert output["confirmed"] is True
    assert output["home"]["formation"] == "4-2-3-1"


@respx.mock
def test_event_stats_command(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    respx.get(f"{BASE}/event/15186861/statistics").mock(
        return_value=httpx.Response(200, json=_load("statistics_minimal.json"))
    )

    exit_code = main([*fast_args, "event-stats", "15186861"])
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert "by_period" in output
    assert "ALL" in output["by_period"]


@respx.mock
def test_fetch_match_raw_rejected(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    """fetch-match doesn't support --raw because it aggregates endpoints."""
    exit_code = main([*fast_args, "fetch-match", "15186861", "--raw"])
    assert exit_code == 2

    captured = capsys.readouterr()
    assert "--raw is not supported" in captured.err


def test_help_works() -> None:
    """--help should exit with 0."""
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


def test_version_works() -> None:
    """--version should exit with 0."""
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0


def test_no_command_errors() -> None:
    """Missing subcommand should error out."""
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


@respx.mock
def test_rounds_command(fast_args: list[str], capsys: pytest.CaptureFixture) -> None:
    respx.get(f"{BASE}/unique-tournament/16/season/58210/rounds").mock(
        return_value=httpx.Response(200, json=_load("rounds_wc2026_minimal.json"))
    )

    exit_code = main([*fast_args, "rounds", "16", "58210"])
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert output["current_round"] == 6
    assert len(output["rounds"]) == 9


@respx.mock
def test_rounds_raw_passthrough(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    fixture = _load("rounds_wc2026_minimal.json")
    respx.get(f"{BASE}/unique-tournament/16/season/58210/rounds").mock(
        return_value=httpx.Response(200, json=fixture)
    )

    exit_code = main([*fast_args, "rounds", "16", "58210", "--raw"])
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert output == fixture


@respx.mock
def test_round_events_command(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    respx.get(
        f"{BASE}/unique-tournament/16/season/58210/events/round/6/slug/round-of-32"
    ).mock(return_value=httpx.Response(200, json=_load("round_events_minimal.json")))

    exit_code = main(
        [
            *fast_args,
            "round-events",
            "16",
            "58210",
            "6",
            "--slug",
            "round-of-32",
        ]
    )
    assert exit_code == 0

    output = json.loads(capsys.readouterr().out)
    assert len(output["events"]) == 2
    assert output["events"][0]["event_id"] == 15186861


@respx.mock
def test_round_events_table_mode(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    respx.get(
        f"{BASE}/unique-tournament/16/season/58210/events/round/6/slug/round-of-32"
    ).mock(return_value=httpx.Response(200, json=_load("round_events_minimal.json")))

    exit_code = main(
        [
            *fast_args,
            "round-events",
            "16",
            "58210",
            "6",
            "--slug",
            "round-of-32",
            "--table",
        ]
    )
    assert exit_code == 0

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 2
    assert lines[0].startswith("15186861 |")
    assert "Scotland" in lines[0]
    assert "Brazil" in lines[0]


@respx.mock
def test_round_events_table_and_raw_rejected(
    fast_args: list[str], capsys: pytest.CaptureFixture
) -> None:
    exit_code = main(
        [
            *fast_args,
            "round-events",
            "16",
            "58210",
            "6",
            "--slug",
            "round-of-32",
            "--table",
            "--raw",
        ]
    )
    assert exit_code == 2
    assert "--table and --raw" in capsys.readouterr().err
