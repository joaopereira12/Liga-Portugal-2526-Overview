# Liga Portugal 2025/26 — Season Overview

A football analytics dashboard for the Portuguese top flight, built on **StatsBomb event
data** for the complete 2025/26 season: 306 matches, 18 teams and ~973,000 on-ball events.

It turns raw event rows into the things an analyst actually wants to look at — percentile
player profiles, pass and shot maps, team style radars, pass networks, a league table with
xG columns, and a drag-and-drop tactical board.

![Home page](assets/screenshots/home.png)

**Stack:** Python 3.13 · Streamlit · pandas · Plotly · PyArrow · a custom React component
wrapping [PitchKit](https://www.npmjs.com/package/@pitchkit/react) for the pitch graphics.

---

## Table of contents

- [Pages](#pages)
  - [Home](#home)
  - [Player Profile](#player-profile)
  - [Compare Players](#compare-players)
  - [League](#league)
  - [Team Analysis](#team-analysis)
  - [Tactical Board](#tactical-board)
- [How the numbers are built](#how-the-numbers-are-built)
- [Running it locally](#running-it-locally)
- [Project layout](#project-layout)
- [Data](#data)
- [Credits and licence](#credits-and-licence)

---

## Pages

### Home

The landing page: what the dashboard is, how much data sits behind it, and the 18 clubs as
tiles painted in their own kit colours with their crest. Click a tile to open that squad,
grouped into goalkeepers, defenders, midfielders and forwards and sorted by minutes played;
click a player's name to jump straight to their profile.

![Home with a squad open](assets/screenshots/home-squad.png)

### Player Profile

Everything about one player on a single screen, coloured in their club's kit colour.

- **KPI cards** — goals, xG, assists, duels won, interceptions.
- **Percentile pizza** — 16 per-90 and percentage metrics, split into Attack, Passing,
  Possession and Defence, ranked against every outfield player with 900+ minutes.
- **Pitch maps** — four tabs: heatmap, passes, shots and carries. The pass and carry maps
  filter by progressive / final third / crosses / assists / into the box; shot dots are
  sized by xG.
- **Metric tables** by phase of play, each with the player's raw value and their percentile bar.

![Player profile](assets/screenshots/player-profile.png)

![Pass map and metric tables](assets/screenshots/player-maps.png)

### Compare Players

Two players head to head: team-coloured cards on either side of a 12-axis radar. Each axis
runs from the 5th to the 95th percentile of the same 900-minute population, so the radar
plots **real** per-90 and percentage values — hovering gives you the actual numbers, not a
rank — with a mirrored stats table underneath.

![Player comparison](assets/screenshots/compare.png)

### League

The season from above: headline numbers, a sortable table with the advanced columns
(xG, xGA, xGD, clean sheets, possession %, pass %, PPDA, press height, OBV), a scatter of
any two metrics using the club crests as markers, and a ranking bar chart in kit colours.
Clicking a row opens that team's page.

Every chart respects the sidebar filters — round range, venue, a single match, or a
selection of opponents.

![League overview](assets/screenshots/league.png)

![Scatter and ranking](assets/screenshots/league-charts.png)

### Team Analysis

One club across three tabs.

**Overview** — KPI cards, xG for and against by 15-minute block, a 9-axis style radar and
the full match log.

![Team overview](assets/screenshots/team-overview.png)

**Attack & Defence** — shooting, possession, defending and set-piece tables, each metric
shown both *for* and *against*.

![Attack and defence](assets/screenshots/team-phases.png)

**Shape & Maps** — average positions and pass network (each starter's events cut at the
minute they were substituted off, so a replacement's touches never land on the starter's
dot), plus a territory heatmap and a shot map that can be flipped to shots conceded.

![Shape and maps](assets/screenshots/team-maps.png)

![Territory and shot map](assets/screenshots/team-territory.png)

### Tactical Board

A scratchpad. Pick one of the 12 formations that actually appeared this season and a squad,
and the eleven is placed on a vertical pitch — keeper at the bottom, team attacking upwards.

- Drag a piece anywhere on the pitch, or nudge a focused one with the arrow keys.
- Drag a name from the squad list onto a piece to swap the two, so the pitch always holds
  exactly eleven players.
- Changing formation keeps your edited eleven and re-places an untouched one by role.

Players are matched to the new shape by **where their role actually plays** (league-wide
average position), solved with the Hungarian algorithm — so dropping a 4-3-3 squad into a
3-5-2 pulls a full back into the back three and pushes a winger out to wing back, rather
than following lineup order. Nothing is written back; it is a thinking tool.

![Tactical board](assets/screenshots/tactical-board.png)

---

## How the numbers are built

A few choices are deliberate, and worth knowing before you read a number off the screen:

- **Minutes are rebuilt from the events**, not taken from a column: Starting XI lineups,
  substitution times, red cards and half-end times, stoppage time included.
- **Percentiles** are computed against outfield players with 900+ minutes. Percentages with
  too few attempts are left blank rather than shown as a misleading 100%.
- **"Progressive"** means the ball ends at least 25% closer to the opposition goal.
- **PPDA** leaves out StatsBomb's `Pressure` events on purpose. PPDA was defined on Opta
  data, which has no pressure event; including the ~94k of them here deflates every value
  roughly fivefold (2.8 instead of 12.6).
- **Possession** is the share of on-ball events, not of time — `duration` is null on 24% of
  events.
- **Cards are left out** of every table, because about a quarter of them are missing upstream.
- **Goals** are shot goals plus own goals for, which matches the scoreboard on all 612
  team-match rows.
- Tackle success and aerial success are separate metrics: StatsBomb records a won aerial on
  the pass, shot or clearance, not as a duel.

---

## Running it locally

Needs Python 3.13 and the committed parquet files in `data/processed/`. There is no
`requirements.txt` yet; the app needs:

```powershell
python -m venv .venv
.venv\Scripts\pip install streamlit pandas plotly pyarrow
```

Then, **from the repository root** (the loaders read `data/processed` by relative path):

```powershell
.venv\Scripts\streamlit.exe run app.py
```

Tested with Streamlit 1.66, pandas 3.1, Plotly 7.1 and PyArrow 26.

### The PitchKit component

The pizza, radar, pitch maps and tactical board are drawn by a custom Streamlit component
wrapping the PitchKit React library. **Its build output is committed**, so running the app
needs no Node at all. Only if you change the frontend:

```powershell
cd src/components/pitchkit/frontend
npm install
npm run build   # or: npm run watch
```

Then commit the rebuilt `dist/` along with the source change.

---

## Project layout

```
app.py                      st.navigation — registers the pages
views/                      one file per page
  home.py  player_detail.py  compare.py  teams.py  team_detail.py  tactical_board.py
src/
  loaders.py                cached parquet reads, column lists per event type
  player_aggregation.py     per-player stats, percentiles, pizza, radar, map shaping
  minutes.py                real minutes rebuilt from lineups and substitutions
  team_aggregation.py       one row per team per match, plus pure filters over it
  team_maps.py              event-level team views: lineups, networks, heatmaps, shots
  formations.py             formation notation, preset slots, role-aware assignment
  viz.py                    Plotly figure builders (pitch, heatmap, radar, bars)
  team_colors.py            kit colours, theme-safe shades
  logos.py                  club crests as base64 data URIs
  sidebar.py                shared team filters
  components/pitchkit/      Streamlit ↔ React component (Python wrapper + Vite frontend)
data/processed/             the parquet files the app reads
assets/logos/               128px club crests
```

The three layers only depend downwards: **loaders → aggregation → views**, with `viz.py`
and the PitchKit component as pure figure builders that take prepared DataFrames.

## Data

| File | Contents |
|---|---|
| `events_filtrados.parquet` | ~973k events, 89 columns, StatsBomb schema with flattened `*_x` / `*_y` locations |
| `dim_jogadores.parquet` | player id, name, team, position |
| `dim_equipas.parquet` | the 18 clubs |
| `dim_jogos.parquet` | 306 matches with scores, stadium, referee and managers |

Coordinates are on the StatsBomb 120×80 pitch. The dimension tables keep their original
Portuguese column names because they come straight from the pipeline; everything derived in
the app is named in English.

`data/prepare_data.py` pulls the matches through `statsbombpy` (competition 13, season 318)
using `SB_USER` / `SB_PASS` from a local `.env`. It is a work in progress and the processed
files are committed, so the app runs without it.

## Credits and licence

- Event data: **StatsBomb**.
- Pitch graphics: **[PitchKit](https://www.npmjs.com/package/@pitchkit/react)** (`@pitchkit/react`).
- Club crests from TheSportsDB and Wikipedia; they are club and league trademarks and are
  used here for identification only.

Code released under the [MIT Licence](LICENSE).
