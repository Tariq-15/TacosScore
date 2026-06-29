# Sofascore API — Football Data Extraction Reference

Comprehensive reference for extracting pure football data from tacoscore's undocumented public API. Every field observed in the sample responses is classified below, with notes on what to keep, drop, or treat with caution.

**Scope:** This document covers the six endpoints requested plus related endpoints commonly needed in a complete pipeline. Field classifications are based on direct inspection of API responses for the Scotland vs Brazil match (event `15186861`) with Vinícius Júnior (player `868812`) as the example player.

**Last verified:** 2026-06

---

## 1. Setup notes you cannot skip

### 1.1 Base URL pattern

```
https://www.sofascore.com/api/v1/{resource}
```

No authentication is required. The API responds with `application/json`. Endpoints are publicly accessible but rate-limited and bot-monitored — see Section 10.

### 1.2 Event IDs are per-match, not per-team

Every match has a unique numeric `event_id`. The same teams playing twice produce two different event IDs. Player IDs are global (Vinícius Júnior is `868812` everywhere on Sofascore).

### 1.3 Coordinate conventions vary by endpoint

This is the single biggest source of bugs. There are **two different coordinate systems** in use:

**System A — Pitch grid (heatmap, rating-breakdown):**
- Range: 0–100 on both axes
- `x` is longitudinal: 0 = own goal line, 100 = opposition goal line (for the team this player is on)
- `y` is lateral: 0 and 100 are the touchlines; 50 is centre
- Decimal precision (e.g. `73.5`, `94.6`)

**System B — Goal-relative grid (shotmap):**
- `playerCoordinates.x` ≈ distance from the opposition goal line (so x=3.2 means 3.2 units from the byline — a tap-in)
- `playerCoordinates.y` is lateral, similar to System A
- `goalMouthCoordinates.x` is always 0 (on the goal line itself)
- `goalMouthCoordinates.y` is the lateral point on the goal frame (0–100)
- `goalMouthCoordinates.z` is the height above ground
- The `draw{}` block is a rotated/flipped copy of these coords prepared for canvas rendering — **ignore it for analytics**

**Always normalize to a single internal system at ingest.** Recommended: keep raw values as received, plus a derived `(pitch_x, pitch_y)` in your own normalized 100×100 grid. Don't try to standardize at extract time — the projection is lossy.

### 1.4 `outcome` semantics

In the rating-breakdown action stream, `outcome: true` means the action succeeded. `outcome` missing entirely means it failed — **do not treat missing as null**, treat it as `false`. This applies to passes (completed), dribbles (beat the defender), and tackles (won).

### 1.5 Field classification legend

Used throughout this document:

| Mark | Meaning |
|---|---|
| ✅ KEEP | Pure football data, store it |
| ❌ DROP | UI / web interaction metadata, no analytical value |
| ⚠️ UNKNOWN | Meaning not documented by Sofascore, treat with caution |
| 🔶 PARTIAL | Useful but proprietary or partially documented |

---

## 2. Endpoint 1 — Match statistics

```
GET /api/v1/event/{event_id}/statistics
```

Returns team-level aggregated statistics, split by period (full match, first half, second half).

### 2.1 Top-level shape

```json
{
  "statistics": [
    {
      "period": "ALL" | "1ST" | "2ND",
      "groups": [
        {
          "groupName": "Match overview" | "Shots" | "Attack" | "Passes" | "Duels" | "Defending" | "Goalkeeping",
          "statisticsItems": [ ... ]
        }
      ]
    }
  ]
}
```

The `statistics` array always has three entries (ALL / 1ST / 2ND). Each `period` contains the same `groups` structure with slightly different `statisticsItems` (some stats only appear in ALL — e.g. "Touches in penalty area").

### 2.2 statisticsItems fields

| Field | Example | Class | Notes |
|---|---|---|---|
| `name` | `"Ball possession"` | ❌ DROP | Localized display label — use `key` instead |
| `home` | `"61%"` or `"83/107 (78%)"` | ❌ DROP | Pre-formatted display string — recompute from `homeValue` |
| `away` | `"39%"` | ❌ DROP | Pre-formatted display string |
| `compareCode` | `1` / `2` / `3` | ❌ DROP | UI hint: 1 = home better, 2 = away better, 3 = equal |
| `statisticsType` | `"positive"` / `"negative"` | ❌ DROP | UI colouring: "positive" stats (passes) green-good, "negative" stats (fouls) red-bad |
| `valueType` | `"event"` / `"team"` | ❌ DROP | UI hint: "event" = atomic count, "team" = ratio with denominator |
| `homeValue` | `61` | ✅ KEEP | Numeric value for home team |
| `awayValue` | `39` | ✅ KEEP | Numeric value for away team |
| `homeTotal` | `107` | ✅ KEEP | Denominator for ratios (e.g. `83/107` accurate passes) — optional, only on ratios |
| `awayTotal` | `56` | ✅ KEEP | Denominator for away |
| `renderType` | `1`–`4` | ❌ DROP | UI hint: 1 = number, 2 = percent, 3 = ratio+percent, 4 = just percent |
| `key` | `"ballPossession"` | ✅ KEEP | **The stable machine identifier — primary key for stat lookups** |

### 2.3 Team stat keys catalog

All keys are camelCase. Many overlap with player-level stat keys (Section 3.5).

**Group: Match overview**

| Key | Type | Football meaning |
|---|---|---|
| `ballPossession` | percent | Possession share % |
| `expectedGoals` | float | xG for the team |
| `bigChanceCreated` | count | Big chances (high-quality opportunities) |
| `totalShotsOnGoal` | count | Total shot attempts (Sofascore's misleading name — this is *total shots*, not on-target) |
| `goalkeeperSaves` | count | Saves by team's goalkeeper |
| `cornerKicks` | count | Corner kicks taken |
| `fouls` | count | Fouls committed |
| `passes` | count | Total passes attempted |
| `totalTackle` | count | Total tackle attempts |
| `freeKicks` | count | Free kicks awarded |
| `yellowCards` | count | Yellow cards received |
| `redCards` | count | Red cards received |

**Group: Shots**

| Key | Type | Football meaning |
|---|---|---|
| `totalShotsOnGoal` | count | Total shots (same key as above — Sofascore reuses) |
| `shotsOnGoal` | count | Shots on target |
| `hitWoodwork` | count | Shots hitting the woodwork |
| `shotsOffGoal` | count | Shots off target |
| `blockedScoringAttempt` | count | Shots blocked |
| `totalShotsInsideBox` | count | Shots from inside the penalty area |
| `totalShotsOutsideBox` | count | Shots from outside the penalty area |

**Group: Attack**

| Key | Type | Football meaning |
|---|---|---|
| `bigChanceScored` | count | Big chances converted |
| `accurateThroughBall` | count | Completed through balls |
| `touchesInOppBox` | count | Touches inside opposition penalty area |
| `fouledFinalThird` | count | Times fouled in the final third |
| `offsides` | count | Offside calls |

**Group: Passes**

| Key | Type | Football meaning |
|---|---|---|
| `accuratePasses` | count | Completed passes |
| `throwIns` | count | Throw-ins taken |
| `finalThirdEntries` | count | Times the ball entered the final third under control |
| `finalThirdPhaseStatistic` | ratio | Possession sequences reaching the final third (homeValue/homeTotal) |
| `accurateLongBalls` | ratio | Completed long balls / total long balls |
| `accurateCross` | ratio | Completed crosses / total crosses |

**Group: Duels**

| Key | Type | Football meaning |
|---|---|---|
| `duelWonPercent` | percent | Share of all duels won |
| `dispossessed` | count | Times dispossessed (lost ball under challenge) |
| `groundDuelsPercentage` | ratio | Ground duels won (homeValue/homeTotal) |
| `aerialDuelsPercentage` | ratio | Aerial duels won |
| `dribblesPercentage` | ratio | Dribbles completed (homeValue/homeTotal) |

**Group: Defending**

| Key | Type | Football meaning |
|---|---|---|
| `wonTacklePercent` | ratio | Tackles won (homeValue/homeTotal) |
| `totalTackle` | count | Total tackle attempts |
| `interceptionWon` | count | Interceptions made |
| `ballRecovery` | count | Loose ball recoveries |
| `totalClearance` | count | Defensive clearances |
| `errorsLeadToShot` | count | Defensive errors that led to an opposition shot |
| `errorsLeadToGoal` | count | Defensive errors that led to an opposition goal |

**Group: Goalkeeping**

| Key | Type | Football meaning |
|---|---|---|
| `goalkeeperSaves` | count | Total saves |
| `goalsPrevented` | float | 🔶 Goals prevented metric — appears to be xG of shots faced minus goals conceded (positive = saved more than expected). Sofascore proprietary. |
| `diveSaves` | count | "Big saves" in the UI — likely saves with high difficulty |
| `highClaims` | count | High balls / crosses claimed by GK |
| `punches` | count | Times GK punched the ball clear |
| `goalKicks` | count | Goal kicks taken |

---

## 3. Endpoint 2 — Lineups

```
GET /api/v1/event/{event_id}/lineups
```

The single richest endpoint. Returns the starting eleven plus substitutes for both teams, with every player's individual match statistics nested inside.

### 3.1 Top-level shape

```json
{
  "confirmed": true,
  "home": {
    "players": [ ... ],
    "supportStaff": [],
    "formation": "4-2-3-1",
    "playerColor": { ... },
    "goalkeeperColor": { ... },
    "missingPlayers": []
  },
  "away": { ... same structure ... }
}
```

### 3.2 Side-level fields

| Field | Example | Class | Notes |
|---|---|---|---|
| `confirmed` | `true` | ✅ KEEP | True once official lineup is published (before kickoff it's predicted) |
| `formation` | `"4-2-3-1"` | ✅ KEEP | Tactical formation |
| `playerColor` | `{ primary, number, outline, fancyNumber }` | ❌ DROP | Kit colour rendering |
| `goalkeeperColor` | same | ❌ DROP | GK kit rendering |
| `supportStaff` | `[]` | ⚠️ UNKNOWN | Usually empty — managers are in a separate endpoint (Section 8.2) |
| `missingPlayers` | `[]` | ✅ KEEP when populated | Pre-announced absentees with reason (injury, suspension). Empty in this sample. |

### 3.3 Per-player entry — `player{}` bio object

The `player{}` object is the player's global bio, identical across endpoints.

| Field | Example | Class | Notes |
|---|---|---|---|
| `id` | `868812` | ✅ KEEP | **Stable Sofascore player ID — primary key** |
| `name` | `"Vinícius Júnior"` | ✅ KEEP | Full display name |
| `firstName` | `"Vinícius"` | ✅ KEEP | First name (not always present) |
| `lastName` | `"Junior"` | ✅ KEEP | Last name (not always present) |
| `shortName` | `"Vinícius Jr."` | 🔶 PARTIAL | Display shorthand — useful for compact UIs |
| `slug` | `"vinicius-junior"` | ❌ DROP | URL helper |
| `position` | `"F"` | ✅ KEEP | Career position: G / D / M / F |
| `jerseyNumber` | `"7"` | 🔶 PARTIAL | Career squad number — match-specific shirt is in the outer object |
| `height` | `176` | ✅ KEEP | Height in centimetres |
| `userCount` | `1508976` | ❌ DROP | Sofascore follower count — popularity, not football |
| `gender` | `"M"` | ❌ DROP | Always M in men's football |
| `sofascoreId` | `"ViniJr"` | ❌ DROP | Internal social-style handle |
| `country` | `{ alpha2, alpha3, name, slug }` | ✅ KEEP | Nationality. Note Sofascore uses non-standard codes for some nations (Scotland is `SX`/`SCO`, not an ISO code) |
| `marketValueCurrency` | `"EUR"` | ✅ KEEP | Currency for market value |
| `dateOfBirthTimestamp` | `963360000` | ✅ KEEP | Unix seconds — use to compute age at match time |
| `proposedMarketValueRaw` | `{ value: 146000000, currency: "EUR" }` | ✅ KEEP | Transfermarkt-style market valuation |
| `fieldTranslations` | `{ nameTranslation: {...}, shortNameTranslation: {...} }` | ❌ DROP | Translations in Arabic, Bengali, Hindi, Russian |

### 3.4 Per-player entry — match context fields

These sit *outside* `player{}` on the lineup entry:

| Field | Example | Class | Notes |
|---|---|---|---|
| `teamId` | `2829` | 🔶 PARTIAL | **Player's current club ID, NOT the match team ID**. Confusing — use to identify player's club affiliation, not for joining match data |
| `shirtNumber` | `7` | ✅ KEEP | Match-specific shirt number (integer) |
| `jerseyNumber` | `"7"` | ✅ KEEP | Same as shirtNumber but string |
| `position` | `"F"` | ✅ KEEP | **Match-specific position** — may differ from career position in `player.position` |
| `substitute` | `false` | ✅ KEEP | True if started on bench |
| `captain` | `true` | ✅ KEEP | Optional field, only present when true |
| `statistics` | `{ ... }` | ✅ KEEP | The player's match stats — see Section 3.5 |

### 3.5 Per-player `statistics{}` — the full catalog

Every field observed across all players in the sample. Many fields only appear when the value is non-zero (Sofascore omits zero counters), so treat **missing fields as 0**.

**Passing**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `totalPass` | count | ✅ KEEP | All passes attempted |
| `accuratePass` | count | ✅ KEEP | Completed passes |
| `totalLongBalls` | count | ✅ KEEP | Long passes attempted |
| `accurateLongBalls` | count | ✅ KEEP | Completed long passes |
| `totalCross` | count | ✅ KEEP | Crosses attempted |
| `accurateCross` | count | ✅ KEEP | Completed crosses |
| `accurateOwnHalfPasses` | count | ✅ KEEP | Completed passes in own half |
| `totalOwnHalfPasses` | count | ✅ KEEP | All passes attempted in own half |
| `accurateOppositionHalfPasses` | count | ✅ KEEP | Completed passes in opposition half |
| `totalOppositionHalfPasses` | count | ✅ KEEP | All passes attempted in opposition half |
| `keyPass` | count | ✅ KEEP | Passes leading directly to a shot |
| `goalAssist` | count | ✅ KEEP | Assists (passes leading to a goal) |
| `expectedAssists` | float | ✅ KEEP | xA — expected assists |

**Shooting**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `totalShots` | count | ✅ KEEP | Total shots taken |
| `shotOffTarget` | count | ✅ KEEP | Shots off target |
| `onTargetScoringAttempt` | count | ✅ KEEP | Shots on target |
| `blockedScoringAttempt` | count | ✅ KEEP | Shots blocked |
| `goals` | count | ✅ KEEP | Goals scored |
| `bigChanceCreated` | count | ✅ KEEP | High-quality chances created for teammates |
| `bigChanceMissed` | count | ✅ KEEP | Big chances missed by the player |
| `expectedGoals` | float | ✅ KEEP | xG — expected goals |
| `expectedGoalsOnTarget` | float | ✅ KEEP | xGOT — post-shot expected goals (only counts on-target shots) |

**Dribbling and ball control**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `totalContest` | count | ✅ KEEP | Take-ons attempted (1v1 dribble challenges) |
| `wonContest` | count | ✅ KEEP | Take-ons won |
| `dispossessed` | count | ✅ KEEP | Lost ball when challenged |
| `unsuccessfulTouch` | count | ✅ KEEP | Bad touches (ball ran out of control) |

**Duels**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `duelWon` | count | ✅ KEEP | All duels won (ground + aerial) |
| `duelLost` | count | ✅ KEEP | All duels lost |
| `aerialWon` | count | ✅ KEEP | Aerial duels won |
| `aerialLost` | count | ✅ KEEP | Aerial duels lost |
| `challengeLost` | count | ✅ KEEP | Defensive challenges lost (player tried to dispossess and failed) |

**Defending**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `totalTackle` | count | ✅ KEEP | Tackle attempts |
| `wonTackle` | count | ✅ KEEP | Successful tackles |
| `totalClearance` | count | ✅ KEEP | Defensive clearances |
| `outfielderBlock` | count | ✅ KEEP | Shots blocked by outfield players |
| `interceptionWon` | count | ✅ KEEP | Interceptions |
| `ballRecovery` | count | ✅ KEEP | Loose ball recoveries |
| `clearanceOffLine` | count | ✅ KEEP | Goal-line clearances |
| `lastManTackle` | count | ✅ KEEP | Last-man tackles |
| `errorLeadToAShot` | count | ✅ KEEP | Errors that led to an opposition shot |
| `errorLeadToAGoal` | count | ✅ KEEP | Errors that led to an opposition goal |

**Fouls and discipline**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `fouls` | count | ✅ KEEP | Fouls committed |
| `wasFouled` | count | ✅ KEEP | Times fouled |
| `totalOffside` | count | ✅ KEEP | Offside calls against |

**Goalkeeping** (only on GK players)

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `saves` | count | ✅ KEEP | Total saves |
| `savedShotsFromInsideTheBox` | count | ✅ KEEP | Saves from inside-box shots |
| `goodHighClaim` | count | ✅ KEEP | Crosses successfully claimed |
| `punches` | count | ✅ KEEP | Punched clearances |
| `goalsPrevented` | float | 🔶 PARTIAL | xG of shots faced minus goals conceded (Sofascore proprietary) |
| `keeperSaveValue` | float | ⚠️ UNKNOWN | Custom save-quality metric — meaning not documented |

**Physical / sprint metrics** (from optical tracking, only on top leagues / internationals)

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `topSpeed` | float | ✅ KEEP | Top speed reached in km/h |
| `kilometersCovered` | float | ✅ KEEP | Total distance covered in km |
| `numberOfSprints` | count | ✅ KEEP | Number of sprints (>24 km/h threshold, typically) |
| `metersCoveredRunningKm` | float | ✅ KEEP | Distance covered running (medium intensity) in km |
| `metersCoveredHighSpeedRunningKm` | float | ✅ KEEP | Distance covered at high speed in km |
| `metersCoveredSprintingKm` | float | ✅ KEEP | Distance covered sprinting in km |

**Ball carries** (progressive runs with the ball)

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `totalBallCarriesDistance` | float | ✅ KEEP | Total metres carried with the ball |
| `ballCarriesCount` | count | ✅ KEEP | Number of distinct ball carries |
| `totalProgression` | float | ✅ KEEP | Net forward progression in metres (negative = retreated) |
| `bestBallCarryProgression` | float | ✅ KEEP | Longest single forward progression |
| `totalProgressiveBallCarriesDistance` | float | ✅ KEEP | Total distance of carries that meet "progressive" threshold |
| `progressiveBallCarriesCount` | count | ✅ KEEP | Number of progressive carries |

**Engagement summary**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `touches` | count | ✅ KEEP | Total ball touches |
| `minutesPlayed` | count | ✅ KEEP | Minutes played |
| `possessionLostCtrl` | count | ✅ KEEP | Times possession was lost while in control |

**Rating**

| Key | Type | Class | Football meaning |
|---|---|---|---|
| `rating` | float | ✅ KEEP | Sofascore rating (0–10) — the headline number |
| `ratingVersions.original` | float | 🔶 PARTIAL | Same as `rating` — the original algorithm |
| `ratingVersions.alternative` | float | 🔶 PARTIAL | Alternative rating algorithm — sometimes diverges meaningfully |
| `shotValueNormalized` | float | 🔶 PARTIAL | Per-action contribution to rating from shooting actions |
| `passValueNormalized` | float | 🔶 PARTIAL | Per-action contribution from passing |
| `dribbleValueNormalized` | float | 🔶 PARTIAL | Per-action contribution from dribbling |
| `defensiveValueNormalized` | float | 🔶 PARTIAL | Per-action contribution from defending |
| `goalkeeperValueNormalized` | float | 🔶 PARTIAL | Per-action contribution from goalkeeping (GK only) |

The `*ValueNormalized` fields appear to be the per-category contributions feeding the overall rating. Sofascore does not publish the exact weighting formula, but these are stable features for ML models.

**Metadata**

| Key | Class | Notes |
|---|---|---|
| `statisticsType.sportSlug` | ❌ DROP | Always `"football"` |
| `statisticsType.statisticsType` | ❌ DROP | Always `"player"` |

---

## 4. Endpoint 3 — Rating breakdown (event action stream)

```
GET /api/v1/event/{event_id}/player/{player_id}/rating-breakdown
```

The **richest spatial source for one player** — every individual on-ball event with coordinates. This is what powers the heatmap.

### 4.1 Top-level shape

```json
{
  "passes": [ ... ],
  "dribbles": [ ... ],
  "defensive": [ ... ],
  "ball-carries": [ ... ]
}
```

Four buckets, each an array of action items. The hyphenated key `"ball-carries"` (with the dash) requires bracket access in most languages: `data["ball-carries"]`, not `data.ball-carries`.

### 4.2 Per-action fields

All on the 0–100 pitch grid (System A coordinates — see Section 1.3).

| Field | Example | Class | Notes |
|---|---|---|---|
| `playerCoordinates` | `{ x: 73, y: 94.6 }` | ✅ KEEP | Start location of the action (player's position) |
| `passEndCoordinates` | `{ x: 74.1, y: 79.6 }` | ✅ KEEP | End location (where ball arrived). Present on `pass` and `ball-carry`, absent on `dribble` and defensive actions |
| `eventActionType` | `"pass"` / `"dribble"` / `"ball-recovery"` / `"tackle"` / `"ball-carry"` | ✅ KEEP | Action discriminator |
| `isHome` | `false` | ✅ KEEP | Which side the player was on |
| `outcome` | `true` (or missing) | ✅ KEEP | True = success. **Missing = failure**, not null |
| `keypass` | `false` | ✅ KEEP | True if the pass led to a shot |

### 4.3 What `eventActionType` values appear in each bucket

| Bucket | Action types observed |
|---|---|
| `passes` | `"pass"` only |
| `dribbles` | `"dribble"` only |
| `defensive` | `"ball-recovery"`, `"tackle"` |
| `ball-carries` | `"ball-carry"` only |

The `eventActionType` field is technically redundant once you know which bucket the item came from, but storing it lets you flatten into a single unified action stream.

### 4.4 Coverage caveat

This endpoint only includes **rating-relevant actions**. Some touches (e.g. a one-time control pass nobody cares about) may not appear here even though they show in the heatmap. Don't expect `len(actions) == player.touches`.

---

## 5. Endpoint 4 — Player statistics (per match)

```
GET /api/v1/event/{event_id}/player/{player_id}/statistics
```

### 5.1 Top-level shape

```json
{
  "player": { ... bio object, same as in lineups ... },
  "team": { ... team object ... },
  "statistics": { ... same as lineups.statistics ... },
  "position": "F",
  "extra": null
}
```

### 5.2 Relationship to lineups

The `statistics{}` block is **identical to the one nested inside `/lineups`** for the same player. If you have already fetched lineups, this endpoint is redundant unless you only need one player and want to avoid parsing the whole lineup tree.

### 5.3 The `team{}` object (new — not seen in lineups)

| Field | Example | Class | Notes |
|---|---|---|---|
| `id` | `4748` | ✅ KEEP | Sofascore team ID |
| `name` | `"Brazil"` | ✅ KEEP | Team name |
| `shortName` | `"Brazil"` | 🔶 PARTIAL | Short display name |
| `nameCode` | `"BRA"` | ✅ KEEP | 3-character team code (useful for compact display) |
| `slug` | `"brazil"` | ❌ DROP | URL helper |
| `gender` | `"M"` | ❌ DROP | |
| `sport` | `{ name: "Football", slug, id: 1 }` | ❌ DROP | Always football here |
| `userCount` | `3052712` | ❌ DROP | Follower count |
| `ranking` | `6` | ✅ KEEP | FIFA / league ranking |
| `disabled` | `false` | ❌ DROP | Internal flag |
| `national` | `true` | ✅ KEEP | Distinguishes national teams from clubs |
| `type` | `0` | ⚠️ UNKNOWN | Internal team-type flag |
| `teamColors` | `{ primary, secondary, text }` | ❌ DROP | Kit rendering |
| `fieldTranslations` | `{ ... }` | ❌ DROP | i18n |

### 5.4 Top-level extras

| Field | Class | Notes |
|---|---|---|
| `position` | ✅ KEEP | Match position (duplicate of value inside player) |
| `extra` | ⚠️ UNKNOWN | Always null in observed samples — possibly extension point for future fields |

---

## 6. Endpoint 5 — Player heatmap

```
GET /api/v1/event/{event_id}/player/{player_id}/heatmap
```

### 6.1 Top-level shape

```json
{
  "heatmap": [
    { "x": 63, "y": 91 },
    { "x": 73, "y": 94 }
  ]
}
```

A flat list of touch coordinates on the System A pitch grid. **Integer values only** in this endpoint, unlike rating-breakdown which has decimals.

### 6.2 Fields

| Field | Class | Notes |
|---|---|---|
| `x` | ✅ KEEP | Longitudinal position (0 = own goal end, 100 = opposition goal end) |
| `y` | ✅ KEEP | Lateral position (0 / 100 = touchlines) |

### 6.3 Relationship to rating-breakdown

The heatmap points are **derived from the action coordinates** in rating-breakdown plus additional touches that don't qualify as rating events. If you already have rating-breakdown, you can construct your own heatmap from `playerCoordinates` values — but you'll miss the un-rated touches.

For a heatmap visualization, the heatmap endpoint is preferred (it's denser). For event-by-event analysis, use rating-breakdown.

---

## 7. Endpoint 6 — Player shotmap

```
GET /api/v1/event/{event_id}/shotmap/player/{player_id}
```

### 7.1 Top-level shape

```json
{
  "shotmap": [
    { ... Shot object ... }
  ]
}
```

**Important:** Shots are returned in **reverse chronological order** (last shot first). Sort by `time` ascending if you want the match narrative in order.

### 7.2 Per-shot fields

| Field | Example | Class | Notes |
|---|---|---|---|
| `id` | `7578124` | ✅ KEEP | Unique shot ID |
| `player` | `{ ... }` | 🔶 PARTIAL | Bio object — `id` is the only essential field, rest is duplicate of lineups data |
| `goalkeeper` | `{ ... }` | 🔶 PARTIAL | GK who faced the shot — keep `id` only |
| `isHome` | `false` | ✅ KEEP | Side flag |
| `shotType` | `"goal"` / `"save"` / `"miss"` / `"block"` / `"post"` | ✅ KEEP | Shot outcome |
| `goalType` | `"regular"` / `"penalty"` / `"own"` | ✅ KEEP | Only present on goals — distinguishes regular from penalty / own goals |
| `situation` | `"assisted"` / `"fast-break"` / `"regular"` / `"set-piece"` / `"corner"` / `"free-kick"` / `"penalty"` | ✅ KEEP | How the shooting opportunity arose |
| `bodyPart` | `"left-foot"` / `"right-foot"` / `"head"` / `"other"` | ✅ KEEP | Which body part struck the ball |
| `playerCoordinates` | `{ x: 13.6, y: 40.1, z: 0 }` | ✅ KEEP | System B coords: distance from goal line + lateral + height |
| `goalMouthLocation` | `"low-left"`, `"high-centre"`, `"close-left"`, etc. | ✅ KEEP | Discrete zone on the goal frame |
| `goalMouthCoordinates` | `{ x: 0, y: 53.4, z: 19 }` | ✅ KEEP | Continuous coords: x always 0 (on goal line), y lateral, z height |
| `blockCoordinates` | `{ x: 10.3, y: 42.2, z: 0 }` | ✅ KEEP | Where the shot was blocked / saved (only on `block` and `save` shotType) |
| `xg` | `0.0497` | ✅ KEEP | Expected goals — pre-shot quality |
| `xgot` | `0` | ✅ KEEP | Expected goals on target — post-shot quality. 0 for off-target shots |
| `time` | `90` | ✅ KEEP | Match minute |
| `addedTime` | `6` | ✅ KEEP | Stoppage time minute (optional, only when in added time) |
| `timeSeconds` | `5743` | ✅ KEEP | Absolute seconds from kickoff — best for precise timing |
| `periodTimeSeconds` | `343` | ✅ KEEP | Seconds since start of current half |
| `reversedPeriodTime` | `1` | ❌ DROP | Minutes remaining in period — UI countdown helper |
| `reversedPeriodTimeSeconds` | `557` | ❌ DROP | Seconds remaining in period |
| `draw` | `{ start, block?, end, goal }` | ❌ DROP | Pre-rotated coords for canvas drawing — recompute from raw coords if needed |
| `incidentType` | `"shot"` | ❌ DROP | Always "shot" in this endpoint — useful only in `/incidents` (Section 8) |

### 7.3 The `draw{}` block decoded

For reference if you ever need it:

```
draw.start  = { x: playerCoords.y,        y: playerCoords.x }       // swapped
draw.block  = { x: blockCoords.y,         y: blockCoords.x }        // when present
draw.end    = { x: goalMouthCoords.y,     y: 0 }
draw.goal   = { x: goalMouthCoords.y,     y: f(goalMouthCoords.z) } // z mapped to a height-on-screen
```

So `draw` is just System B with axes swapped and z mapped to screen-y. **Do not use this for analytics** — work from the raw coordinates.

### 7.4 goalMouthLocation zone reference

Discrete zones for shot placement on the goal frame:

| Zone | Approximate area |
|---|---|
| `low-left` | Lower-left corner |
| `low-centre` | Lower-middle |
| `low-right` | Lower-right corner |
| `high-left` | Upper-left corner |
| `high-centre` | Upper-middle (crossbar zone) |
| `high-right` | Upper-right corner |
| `close-left` | Wide-left miss (outside post) |
| `close-right` | Wide-right miss (outside post) |
| `left` | Far-left miss |
| `right` | Far-right miss |

For precise positioning, use `goalMouthCoordinates` instead.

---

## 8. Additional endpoints commonly needed

These weren't in your list but you'll want them for a complete extraction pipeline. The structures below are based on Sofascore conventions — verify by fetching them yourself before relying on field-level details.

### 8.1 Match basics

```
GET /api/v1/event/{event_id}
```

Returns the foundation object for the match: home/away team objects, kickoff timestamp, current score, status, tournament, season, round, venue, referee, and weather. Essential for any pipeline — call this **first** for every event, then use its data to drive subsequent calls.

### 8.2 Managers

```
GET /api/v1/event/{event_id}/managers
```

Returns home and away managers as `{ homeManager, awayManager }` with bio fields similar to the player object.

### 8.3 Match incidents

```
GET /api/v1/event/{event_id}/incidents
```

Chronological feed of match events: goals, cards, substitutions, penalties, VAR decisions. Use this for the match timeline rather than reconstructing from shotmap + lineups. Each incident has `incidentType` (`"goal"` / `"card"` / `"substitution"` / `"varDecision"` / etc.), `time`, `addedTime`, and type-specific fields.

### 8.4 Best players summary

```
GET /api/v1/event/{event_id}/best-players-summary
```

Sofascore's man-of-the-match selections and top performers per side. Useful as a labelled target for ML models.

### 8.5 Momentum graph

```
GET /api/v1/event/{event_id}/graph
```

Returns the xG-over-time / momentum graph data. Good for match-narrative visualizations.

### 8.6 Pregame form

```
GET /api/v1/event/{event_id}/pregame-form
```

Each team's form coming into the match — recent results and stats.

### 8.7 Head-to-head

```
GET /api/v1/event/{event_id}/h2h/events
```

Recent matches between the same two teams.

### 8.8 Player profile

```
GET /api/v1/player/{player_id}
```

Global player profile (no event ID) — career club, current team, contract info, full bio. Useful for enriching match data with player context.

### 8.9 Player season statistics

```
GET /api/v1/player/{player_id}/unique-tournament/{tournament_id}/season/{season_id}/statistics/overall
```

Aggregated season-level statistics for a player in a specific competition.

---

## 9. Recommended normalized data model

For storing extracted data in a relational database or columnar store (Postgres, BigQuery, Parquet).

### 9.1 Core entities

```sql
CREATE TABLE players (
  player_id           bigint PRIMARY KEY,
  name                text,
  first_name          text,
  last_name           text,
  position_career     char(1),         -- G/D/M/F
  date_of_birth       date,            -- from dateOfBirthTimestamp
  height_cm           int,
  nationality_alpha3  char(3),
  current_club_id     bigint,
  market_value_eur    bigint,
  updated_at          timestamptz
);

CREATE TABLE teams (
  team_id       bigint PRIMARY KEY,
  name          text,
  short_code    char(3),               -- nameCode
  is_national   bool,
  ranking       int,
  updated_at    timestamptz
);

CREATE TABLE events (
  event_id        bigint PRIMARY KEY,
  tournament_id   bigint,
  season_id       bigint,
  home_team_id    bigint REFERENCES teams,
  away_team_id    bigint REFERENCES teams,
  kickoff_ts      timestamptz,
  status          text,
  home_score      int,
  away_score      int,
  venue           text,
  referee         text
);
```

### 9.2 Match-level tables

```sql
CREATE TABLE match_lineups (
  event_id            bigint REFERENCES events,
  player_id           bigint REFERENCES players,
  team_id             bigint REFERENCES teams,
  position_match      char(1),
  shirt_number        int,
  is_substitute       bool,
  is_captain          bool,
  formation_position  int,             -- optional, from formation index
  PRIMARY KEY (event_id, player_id)
);

CREATE TABLE match_team_stats (
  event_id    bigint REFERENCES events,
  team_id     bigint REFERENCES teams,
  period      char(3),                 -- ALL / 1ST / 2ND
  stat_key    text,
  value       numeric,
  total       numeric,                 -- denominator if ratio
  PRIMARY KEY (event_id, team_id, period, stat_key)
);

CREATE TABLE match_player_stats (
  event_id    bigint REFERENCES events,
  player_id   bigint REFERENCES players,
  stat_key    text,
  value       numeric,
  PRIMARY KEY (event_id, player_id, stat_key)
);
```

### 9.3 Event-action tables

```sql
CREATE TABLE match_actions (
  event_id     bigint REFERENCES events,
  player_id    bigint REFERENCES players,
  action_seq   int,
  action_type  text,                   -- pass / dribble / ball-carry / tackle / ball-recovery
  x_start      numeric(5,2),
  y_start      numeric(5,2),
  x_end        numeric(5,2),           -- nullable
  y_end        numeric(5,2),           -- nullable
  outcome      bool,
  is_keypass   bool,
  PRIMARY KEY (event_id, player_id, action_seq)
);

CREATE TABLE match_shots (
  shot_id              bigint PRIMARY KEY,
  event_id             bigint REFERENCES events,
  player_id            bigint REFERENCES players,
  goalkeeper_id        bigint REFERENCES players,
  minute               int,
  added_time           int,
  time_seconds         int,
  shot_type            text,           -- goal / save / miss / block / post
  goal_type            text,           -- regular / penalty / own (nullable)
  situation            text,
  body_part            text,
  player_x             numeric(5,2),
  player_y             numeric(5,2),
  player_z             numeric(5,2),
  goal_mouth_y         numeric(5,2),
  goal_mouth_z         numeric(5,2),
  goal_mouth_zone      text,           -- goalMouthLocation
  block_x              numeric(5,2),   -- nullable
  block_y              numeric(5,2),   -- nullable
  xg                   numeric(8,6),
  xgot                 numeric(8,6)
);

CREATE TABLE match_heatmap (
  event_id    bigint REFERENCES events,
  player_id   bigint REFERENCES players,
  point_seq   int,
  x           numeric(5,2),
  y           numeric(5,2),
  PRIMARY KEY (event_id, player_id, point_seq)
);
```

### 9.4 Design notes

- **Long-format stat tables** beat wide schemas. There are 60+ player stat fields and Sofascore adds new ones over time — long format avoids schema migrations.
- **Use `stat_key` not localized names** as the keys.
- **Store coordinates as `numeric(5,2)`** (or float32) — they have one decimal in some endpoints.
- **Treat missing `outcome` as false** at ETL time so downstream queries don't need to handle null.
- **Don't denormalize player bio into lineups** — store once in `players`, join on `player_id`.

---

## 10. Extraction pipeline pattern

### 10.1 Recommended fetch order per event

```
1. /event/{event_id}                         → events row, get team ids
2. /event/{event_id}/lineups                 → match_lineups + match_player_stats + player_ids
3. /event/{event_id}/statistics              → match_team_stats (all periods)
4. /event/{event_id}/incidents               → match timeline (goals, cards, subs)
5. /event/{event_id}/managers                → manager info

For each player who appeared:
6. /event/{event_id}/player/{pid}/heatmap          → match_heatmap
7. /event/{event_id}/player/{pid}/rating-breakdown → match_actions
8. /event/{event_id}/shotmap/player/{pid}          → match_shots (skip if player has 0 shots)
```

You don't need the per-player `/statistics` endpoint — that data is already in `/lineups`.

### 10.2 Skipping unnecessary calls

- **Shotmap**: only call for players with `totalShots > 0` in their lineup statistics. Saves ~70% of shotmap calls.
- **Rating breakdown**: only call for players who actually played (`minutesPlayed > 0`). Bench players have empty breakdowns.
- **Heatmap**: only for players with `touches > 5` (very brief subs may have <5 touches and produce sparse heatmaps).

### 10.3 Rate limiting

Sofascore actively monitors for scraping. Practical limits I'd suggest:

- **1 request per 1.5–2 seconds** is the safe baseline
- Add jitter (±500ms) so requests don't look mechanical
- Rotate user-agent strings between requests
- Include a `Referer: https://www.sofascore.com/` header
- Back off on 429 responses with exponential wait (start at 30s, double each retry)
- Persist progress to disk so a rate-limit hit doesn't lose hours of work

Roughly: a full Premier League match (22 starters + ~10 subs) needs about 35–45 API calls and takes 1–1.5 minutes at safe rate. A full Premier League season = ~380 matches ≈ 8–10 hours of fetching.

### 10.4 What to fetch only once

- **Player bio** (`/player/{id}`) — fetch once, refresh monthly or when market value matters
- **Team info** (`/team/{id}`) — fetch once per team per season
- **Tournament metadata** — once per season

The match-specific data (the eight endpoints above) is what you fetch repeatedly.

---

## 11. Coordinate normalization recipes

### 11.1 Heatmap / rating-breakdown → standard pitch (105m × 68m)

```python
def to_standard_pitch(x_pct, y_pct):
    """Sofascore (0–100, 0–100) → standard (0–105m, 0–68m)."""
    return (x_pct * 1.05, y_pct * 0.68)
```

### 11.2 To StatsBomb pitch (120 × 80)

```python
def to_statsbomb(x_pct, y_pct):
    """Sofascore (0–100, 0–100) → StatsBomb (0–120, 0–80)."""
    return (x_pct * 1.20, y_pct * 0.80)
```

### 11.3 Shotmap System B → standard pitch

System B is goal-relative (x = distance from goal line) and only covers shooting positions. To map onto a full-pitch view:

```python
def shotmap_to_pitch(player_coords, attack_direction="right"):
    """
    Sofascore shotmap player coords → standard pitch (0–105, 0–68).
    `attack_direction` tells you which goal the team is shooting at this half.
    """
    # System B x is "distance from opposition goal line"
    if attack_direction == "right":
        pitch_x = 105 - (player_coords["x"] * 1.05)
    else:
        pitch_x = player_coords["x"] * 1.05
    pitch_y = player_coords["y"] * 0.68
    return (pitch_x, pitch_y)
```

You must know which direction the team attacks in each half — this isn't in the shotmap response. Get it from `/event/{id}` (team home/away) or by convention (attacks the same goal both halves in your normalized view).

### 11.4 Reconciling heatmap (System A) with shotmap (System B)

For Vinícius in the sample: `playerCoordinates.x` for his shots is in the range 3–29 (System B = close to goal). His heatmap points (System A) have `x` values mostly 60–100 (= attacking third). Both describe the same attacking-half positioning, just on different scales.

A safe internal normalization: store both raw and a derived `(pitch_x_attack, pitch_y_attack)` where x=100 is always "facing opposition goal" regardless of source system.

---

## 12. Common pitfalls and quirks

1. **Missing fields default to zero, not null.** A player with no goals has no `goals` field at all in their statistics object. Always use `stats.get("goals", 0)` in Python or equivalent.

2. **The `outcome` field follows the same pattern.** Missing = failure.

3. **Shotmap is reverse-chronological.** Sort by `time` ascending before processing.

4. **`teamId` in lineups means the player's club, not the match team.** For the match team, use the side wrapper (home/away) or the event's `homeTeam`/`awayTeam`.

5. **`shotType: "post"` exists** (hit the woodwork) but didn't appear in this match's sample.

6. **`shotType: "save"` includes "save no goal"** — the keeper saved it. To find on-target shots, use `shotType IN ("save", "goal")`. To find all on-target shots in player stats, use `onTargetScoringAttempt`.

7. **`xg` is pre-shot, `xgot` is post-shot.** xG measures the chance quality at the moment of the strike (location, body part, situation). xGOT measures the quality of the shot itself once it's taken — only on-target shots have non-zero xGOT. xGOT > xG means the shot was better placed than average; xGOT < xG means it was a tame on-target shot.

8. **Sofascore country codes are non-standard.** Scotland is `SX` (alpha2) and `SCO` (alpha3), neither of which is ISO. England is `EN`/`ENG`. Maintain a mapping table if you need ISO codes.

9. **`renderType` is a UI hint, not data type.** Two stats with the same numeric type can have different renderType (one shown as percent, one as ratio). Don't infer type from renderType.

10. **Some stats appear only in ALL period, not 1ST/2ND.** Examples: `touchesInOppBox`, `finalThirdPhaseStatistic`. Don't assume every stat is in every period.

11. **Substitutes who didn't play have empty stats.** They appear in lineups with `"substitute": true` and `statistics: { totalShots: 0, statisticsType: {...} }` — i.e. basically empty. Check `minutesPlayed > 0` before processing.

12. **`expectedAssists` is decimal precision.** `0.466125` not `0.47`. Round only at presentation time, not at storage.

13. **Physical metrics (`topSpeed`, `kilometersCovered`, etc.) are only available for top leagues and internationals.** Lower divisions and many cup matches return statistics blocks without these fields. Don't make them required.

14. **`keeperSaveValue` is undocumented.** I observed values like `1.5538` and `0.94` but Sofascore doesn't publish what this represents. Store it, but don't rely on its interpretation.

---

## 13. Quick reference — which fields to extract for common analyses

### 13.1 Passing networks

Per match, per player from rating-breakdown `passes[]`:
- `playerCoordinates` (start)
- `passEndCoordinates` (end)
- `outcome`
- `keypass`

Plus from lineups: `player_id`, `team_id`, `position_match` for context.

### 13.2 Expected threat / progressive passes

Same as 13.1, plus from match_actions `ball-carry` entries:
- `x_start`, `y_start`, `x_end`, `y_end`
- Filter to progressive only (≥10m forward progression by convention)

### 13.3 Shot quality analysis

From shotmap per shot:
- `playerCoordinates.x, y` (where it was taken)
- `xg`, `xgot`
- `shotType` (goal / save / miss / block / post)
- `situation`, `bodyPart`
- `goalMouthLocation` or `goalMouthCoordinates` (where it ended up)

### 13.4 Player rating prediction (ML)

From lineups statistics, the full statistics object plus the `*ValueNormalized` fields as features. The rating itself is the target.

### 13.5 Heatmap visualization

Heatmap endpoint, no transformation needed. Apply 2D KDE with bandwidth ~6 pixels on a 100×100 grid for smooth output.

### 13.6 Team tactical comparison

From `/statistics` endpoint, period = ALL:
- `ballPossession`, `expectedGoals`, `totalShotsOnGoal`, `accuratePasses`, `finalThirdEntries`, `aerialDuelsPercentage`, `groundDuelsPercentage`

These six stats give a tactical fingerprint per match.

---

## 14. Operational notes

### 14.1 Versioning and stability

The API is undocumented and Sofascore does not guarantee stability. New fields appear without notice (especially ML-driven metrics like `keeperSaveValue`). Old fields rarely disappear, but the meaning can shift — `goalkeeperSaves` once meant "shots saved" and now appears to mean "save events" (which differ when a shot has multiple touches).

Build your extractor to **store unknown fields as raw JSON** in a `raw_extra` column rather than discarding them. This way, when Sofascore adds `pressuresApplied` next month, you'll have the data already.

### 14.2 Backfill vs incremental

For a new pipeline, backfill ranges of `event_id` rather than tournament-by-tournament. Event IDs are mostly monotonic by date — bracketing a date range tells you the rough event ID window. Be defensive: not all IDs in a range are valid matches.

### 14.3 Legal posture

The API is publicly accessible but Sofascore's terms of service prohibit scraping for commercial purposes. For academic, research, or personal use this is widely tolerated, but don't redistribute the raw data or build commercial products on top without licensing the official data feed. For published research, cite the data source as "data extracted from public Sofascore endpoints" and note the extraction date.

---

## Appendix A — Endpoint quick index

| Endpoint | Purpose | Key fields |
|---|---|---|
| `/event/{id}` | Match basics | Teams, score, kickoff, status, venue, referee |
| `/event/{id}/statistics` | Team stats (per period) | All team-level stats by group |
| `/event/{id}/lineups` | Lineups + player stats | Player bios, formation, full statistics block |
| `/event/{id}/incidents` | Match timeline | Goals, cards, subs, VAR |
| `/event/{id}/managers` | Managers | Home / away manager bios |
| `/event/{id}/graph` | Momentum graph | xG-over-time series |
| `/event/{id}/best-players-summary` | MOTM and top performers | Per-side highlights |
| `/event/{id}/pregame-form` | Pre-match form | Recent results both sides |
| `/event/{id}/h2h/events` | Head-to-head history | Past meetings |
| `/event/{id}/player/{pid}/statistics` | Single-player match stats | Redundant with lineups for full-team extraction |
| `/event/{id}/player/{pid}/heatmap` | Touch heatmap | List of {x, y} points |
| `/event/{id}/player/{pid}/rating-breakdown` | Event action stream | Passes, dribbles, defensive, ball-carries |
| `/event/{id}/shotmap/player/{pid}` | Shotmap for one player | All shots with xG, xGOT, coords |
| `/player/{pid}` | Global player profile | Career bio, current club |
| `/team/{id}` | Global team profile | Squad, season, league |

---

## Appendix B — Field count summary

| Endpoint | Fields observed | KEEP | DROP | UNKNOWN/PARTIAL |
|---|---|---|---|---|
| `/statistics` (team) | 12 per stat item | 5 | 7 | 0 |
| `/lineups` player bio | 16 | 9 | 6 | 1 |
| `/lineups` match context | 7 | 6 | 0 | 1 |
| `/lineups` statistics | 62 | 55 | 2 | 5 |
| `/rating-breakdown` per action | 6 | 6 | 0 | 0 |
| `/statistics` (player) team object | 13 | 5 | 7 | 1 |
| `/heatmap` per point | 2 | 2 | 0 | 0 |
| `/shotmap` per shot | 23 | 17 | 4 | 2 |

The `/lineups` statistics block alone is roughly 90% of the football data in any match — it's the highest-value endpoint.

---

*End of reference.*
