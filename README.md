<p align="center">
  <img src="TacosScore.png" alt="TacosScore" width="220"/>
</p>

# TacosScore

**Football analytics from Sofascore** — typed models, pandas DataFrames, and rate-limited API access built for **football analysts**.

> TacosScore is unaffiliated with Sofascore. The API is undocumented and used at your own risk — see *Operational considerations* below.

**Author:** Md. Tariquzzamana · **License:** MIT · **Repo:** [github.com/Tariq-15/TacosScore](https://github.com/Tariq-15/TacosScore)

## Install

```bash
pip install tacoscore
```

Development install:

```bash
git clone https://github.com/Tariq-15/TacosScore
cd TacosScore
pip install -e ".[dev]"
```

## Quick start

```python
from tacoscore import SofascoreClient

client = SofascoreClient()

stats = client.event_statistics(15186861)
lineups = client.event_lineups(15186861)
print(f"{lineups.home.formation} vs {lineups.away.formation}")

heatmap = client.player_heatmap(15186861, 868812)
actions = client.player_actions(15186861, 868812)
shots = client.player_shotmap(15186861, 868812)

for shot in shots.shots:
    if shot.shot_type == "goal":
        print(f"Goal at {shot.minute}': xG={shot.xg:.3f}")
```

## Finding matches

Tournament ID `16` = FIFA World Cup; season `58210` = World Cup 2026.

```python
rounds = client.tournament_rounds(16, 58210)
r32 = rounds.by_slug("round-of-32")
matches = client.round_events(16, 58210, r32.round, r32.slug)
```

**CLI:**

```bash
tacoscore rounds 16 58210
tacoscore round-events 16 58210 6 --slug round-of-32 --table
tacoscore fetch-match 15186861
```

## DataFrames (for analysts)

```bash
pip install tacoscore[analysis]
```

```python
lineups = client.event_lineups(12813000)
df = lineups.to_dataframe()   # player_id in first column

from tacoscore import team_stats_to_dataframe, shotmap_to_dataframe
```

**Notebook:** `jupyter notebook notebooks/tacoscore_methods.ipynb`

**Explore script:** `python scripts/explore_data.py --show-raw`

## High-level workflow

```python
match = client.fetch_full_match(15186861)
# match.team_statistics, match.lineups, match.player_data[player_id]
```

## Command-line interface

```bash
tacoscore fetch-match 15186861 --out match.json --pretty
tacoscore lineups 15186861
tacoscore event-stats 15186861 --pretty
tacoscore heatmap 15186861 868812
tacoscore actions 15186861 868812
tacoscore shotmap 15186861 868812
tacoscore player-stats 15186861 868812
```

| Flag | Effect |
|------|--------|
| `--out PATH` | Write to file |
| `--raw` | Original API JSON |
| `--pretty` | Pretty-print JSON |
| `--include-raw` | Keep `raw` on parsed models |
| `--rate-limit SEC` | Request interval (default 1.5s) |

## Async client

```python
import asyncio
from tacoscore import AsyncSofascoreClient

async def main():
    async with AsyncSofascoreClient() as client:
        stats = await client.event_statistics(15186861)

asyncio.run(main())
```

## Module map

```
src/tacoscore/
├── client.py           SofascoreClient (sync)
├── async_client.py     AsyncSofascoreClient
├── cli.py              tacoscore CLI
├── dataframe.py        .to_dataframe() helpers
├── coordinates.py      Pitch coordinate utilities
├── models/             Typed dataclasses
└── parsers/            API JSON → models
```

## Coordinate normalization

```python
from tacoscore.coordinates import system_a_to_pitch, system_b_to_pitch, to_statsbomb
```

See [Sofascore API Reference](./docs/sofascore-api-reference.md).

## Exceptions

```python
from tacoscore import SofascoreError

try:
    match = client.fetch_full_match(15186861)
except SofascoreError as e:
    print(f"Failed: {e}")
```

## Operational considerations

- **Akamai protection** — uses `curl_cffi` with Chrome TLS impersonation (plain `httpx` gets 403).
- **Rate limits** — default 1.5s between requests; Sofascore will block aggressive scraping.
- **Unofficial API** — field names may change; every model keeps full JSON on `.raw`.
- **Research / personal use** — not authorized for commercial scraping.

## Testing

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT — Copyright (c) 2026 Md. Tariquzzamana. See [LICENSE](./LICENSE).
