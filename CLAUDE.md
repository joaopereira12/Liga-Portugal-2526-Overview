# CLAUDE.md

This file guides Claude Code when working in this repository.

## Project overview

Streamlit dashboard for **Liga Portugal 2025/26**, built on StatsBomb event data
(passes, shots, duels, defensive actions, OBV). Code, comments, UI text and
derived metric names are in **English** (e.g. `goals`, `assists`,
`interceptions`); keep new ones in English. The data files and their own
columns are still Portuguese (`dim_jogadores`, `dim_equipas.nome`,
`dim_jogos.resultado`), because they come from the data pipeline.

## Running

A virtualenv lives in `.venv/` (Python 3.13, Streamlit 1.66, pandas 3.x, Plotly,
pyarrow). There is no `requirements.txt` yet. A second, older `venv/` folder
also exists; prefer `.venv/`.

```powershell
.venv\Scripts\streamlit.exe run app.py
```

The player profile uses a custom React component (see PitchKit below). Its build
output in `src/components/pitchkit/frontend/dist/` is committed, so running the
app needs no Node. After changing the frontend, rebuild it (Node 18+):

```powershell
cd src/components/pitchkit/frontend
npm install
npm run build   # or: npm run watch
```

Run from the repo root: `src/loaders.py` reads parquet via the relative path
`data/processed`, and `app.py` registers pages by relative path. There are no
tests, linter config or build step.

## Architecture

Three layers, each only depending on the one below:

1. **`src/loaders.py`** reads the parquet files in `data/processed/`. All loaders
   are `@st.cache_data`. `load_events(columns=...)` reads only the requested
   columns of the large events file. Per-type loaders (`load_shots`,
   `load_passes`, `load_duels`, `load_dribbles`, `load_defensive_actions`) use
   column lists (`COLS_BASE`, `COLS_SHOT`, `COLS_PASS`, `COLS_DRIBBLES`,
   `COLS_DEFENSIVE`) and filter on the StatsBomb `type` column. Add a column to
   the right list before using it downstream. The full events column list is
   kept as a docstring in that file.
2. **`src/player_aggregation.py`** builds derived data for the player pages, also
   cached:
   - `player_full_stats()` gives one row per player with every metric, joined
     with `dim_jogadores`. This is the shared source for rankings, profile and
     comparison.
   - `player_percentiles(min_events=300)` ranks `RADAR_METRICS` among players
     with at least 300 events, using event count as a rough proxy for minutes.
     The compare page and the profile's metric tables still use this.
   - `player_pizza_stats()` / `player_pizza_data()` compute the profile pizza:
     16 per-90 and percentage metrics in `PIZZA_METRICS`, which leaves out the
     KPI-card metrics on purpose. Percentiles are against outfield players
     with `PIZZA_MIN_MINUTES` (900) or more. Percentages with too few attempts
     are left empty. "Progressive" means the ball ends at least 25% closer to
     goal. Tackle and aerial success are separate because StatsBomb records
     won aerials on the pass, shot or clearance, not as a Duel.
   - `compare_radar_metrics()` gives the compare page's 12 radar axes
     (`COMPARE_RADAR_METRICS`). Each axis runs from the 5th to the 95th
     percentile of the same 900-minute population. The radar therefore plots
     real per-90 and % values, and its hover readout shows real numbers.
   - `team_squad(team_id)` lists a team's players with minutes, matches,
     goals and assists. `position_group()` maps StatsBomb positions to
     Goalkeepers, Defenders, Midfielders or Forwards. A wing back counts as a
     defender.
   - `player_radar_data`, `player_heatmap_data` shape data for specific charts.
     `compare_players_stats`, `compare_players_radar` and
     `viz.plot_radar_comparison` are left over from the old compare page and
     unused.

   **`src/minutes.py`** `player_minutes()` rebuilds real minutes played from
   the events: Starting XI lineups, Substitution times, red cards and Half End
   times. Stoppage time is included. A substitute is stored by name only, so
   it is matched within the same match and team. Red cards from "Bad
   Behaviour" events are missed, because that card column was dropped.
3. **`src/viz.py`** holds pure Plotly figure builders that take prepared
   DataFrames: `draw_pitch` (StatsBomb 120x80 pitch), `plot_heatmap`,
   `plot_radar`, `plot_radar_comparison`, `plot_ranking_bar`.

**`src/team_colors.py`** maps `team_id` to each team's main kit colour
(`TEAM_COLORS`, `team_color()`). The player profile colours every accent from
it: cards, panel borders, pizza slices, heatmap and percentile bars. For fills,
use `chart_color()`, which turns near-black kits grey so they show in dark
mode. `team_shades()` gives lighter shades for the pizza groups. Text uses the
team colour only when `readable_in_both_themes()` says it reads in both themes.
Page CSS targets containers by key (`kpi-*`, `panel-*`), which Streamlit
exposes as `st-key-<key>` classes.

**`src/logos.py`** serves the crests in `assets/logos/`. Each is a 128px PNG
named `<team_id>.png`, plus `league.png` (white, so put it on a dark
background) and `league_logo.png`. `logo_uri()` returns a base64 data URI for
use in `st.html` or CSS, and `crest_img()` returns an `<img>` tag. Most come
from TheSportsDB. Sporting CP, Tondela, Vitória and Nacional come from
Wikipedia. They are club and league trademarks.

**`src/components/pitchkit/`** is a Streamlit custom component wrapping the
PitchKit React library (`@pitchkit/react`, pinned at 0.9.0, which is pre-1.0, so
expect breaking changes on upgrade). The Python side exposes `pizza_chart()`,
`radar_chart()` and `pitch_heatmap()`. Both send JSON args to one React app (`frontend/src/main.jsx`)
that switches on `args.kind`. Notes:

- It implements Streamlit's component message protocol directly
  (`componentReady`, `render`, `setFrameHeight`) instead of using
  `streamlit-component-lib`, which would bundle a second copy of React.
- Streamlit's theme is mapped onto PitchKit's `--pitch-*` CSS variables, so
  charts follow light and dark mode.
- PitchKit's density layers (`Heatmap`, `KDE`) need a fixed pixel size, so the
  component measures its own width with a `ResizeObserver`.
- Heatmap points are `[x, y]` lists in StatsBomb coordinates. Individual dots
  are only drawn up to `max_points` (default 500).
- To add a chart, add a view to `VIEWS` in `main.jsx` and a wrapper function in
  `__init__.py`, then rebuild.

**Pages** (`views/`) are registered in `app.py` with `st.navigation`:

| File | Page |
|---|---|
| `views/home.py` | Intro cards, 18 team tiles in kit colours (buttons styled via `st-key-team-<id>`), clicked team's squad by position; a player click opens the profile |
| `views/players.py` | Full stats table plus top-N ranking bar chart |
| `views/player_detail.py` | Team-coloured KPI cards, PitchKit percentile pizza and heatmap, metric tables by phase |
| `views/compare.py` | Head-to-head of 2 players: team-coloured cards either side of a PitchKit radar, mirrored stats table below |

### Cross-page conventions

- **Opening a player**: to open a profile from another page, set the one-shot
  `st.session_state["open_player_id"]` and call
  `st.switch_page("views/player_detail.py")`, as the players table does. The
  profile pops it and keeps `?player_id=` in the URL so links are shareable.
  Opened from the menu, the profile and compare pages start with no player
  picked.
- **Profile to compare**: the profile's Compare button sets the one-shot
  `st.session_state["compare_open_a"]` and switches page. The compare page
  pops it, and before its pickers are created it sets `compare_a` to that
  player and clears `compare_b`. The profile picker is keyed (`profile_player`) and set through session
  state, not `index`, because changing `index` makes Streamlit recreate the
  widget and drop the user's choice.
- **Team filter**: `players.py` reads `st.session_state["filters"]["teams"]`
  (team names matched against `dim_equipas.nome`). Nothing sets it yet:
  `src/sidebar.py` is empty and `render_sidebar()` is commented out in `app.py`.

## Data

`data/processed/` (committed) is what the app reads:

| File | Contents |
|---|---|
| `events_filtrados.parquet` | ~973k events, 89 columns, StatsBomb schema with flattened `*_x`/`*_y` locations |
| `dim_jogadores.parquet` | `player_id` (float64), `player`, `team_id`, `position` |
| `dim_equipas.parquet` | `team_id`, `nome` (18 teams) |
| `dim_jogos.parquet` | 306 matches with scores, teams, stadium, referee, managers, `resultado`, `total_golos` |

Data gotchas:

- `dim_jogadores.player_id` is **float64**. Cast with `.astype(int)` when building
  selectors or matching ids, as the views already do.
- In passes, a **null `pass_outcome` means a completed pass**.
- Duel wins use the outcome list `DUEL_WON`, and a successful dribble has
  `dribble_outcome == "Complete"`.
- Coordinates use the StatsBomb 120x80 pitch.

Pipeline (not fully reproducible from the repo):

- `data/prepare_data.py` pulls matches via `statsbombpy` (competition 13,
  season 318) using `SB_USER` / `SB_PASS` from `.env`. It is a work in progress.
- `datasets/` (untracked) holds the raw `events_final.csv` / `.parquet`.
  `datasets/convert.py` converts CSV to parquet.
- `data/prepare_data.ipynb` parses string `[x, y]` location columns into
  `_x`/`_y` columns, drops unused StatsBomb columns, and writes
  `events_filtrados.parquet`. The code that builds the `dim_*` tables is not
  in the repo.
- `data/data_exploring.ipynb` (untracked) is scratch exploration.

## Known gaps

- No dependency manifest. Add `requirements.txt` if packaging the app.
