# Last Seen

A turn-based stealth game for **SENG 465 — Artificial Intelligence in Game Programming**
(Çankaya University, Dr. Bilgin Avenoğlu). You are a thief: steal the treasure from the vault
of an office building and reach the exit without being caught. Guards hunt you with
hand-written **A\***, **Greedy Best-First Search**, **BFS** and a **belief state**, and every
algorithm can be watched on screen.

![Debug view: a guard chasing the player with A*](docs/figures/screens/debug_chase.png)

**Team:** Senanur Çinkil · Berkay Bostan · Ali Baran Gündoğan

**Poster:** [`docs/poster/LastSeen_SENG465_Poster.pdf`](docs/poster/LastSeen_SENG465_Poster.pdf) ·
**Study guide (Turkish):** [`docs/STUDY_GUIDE.md`](docs/STUDY_GUIDE.md)

## Requirements

- macOS, Linux or Windows
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.15 and the dependencies itself)
- Dependencies: `pygame-ce` (window and drawing), `matplotlib` (charts). Dev: `pytest`, `ruff`.
  No pathfinding or graph library is used.

## Install and run

```bash
uv sync                      # create .venv with Python 3.15 and the dependencies
uv run last-seen             # open the game (same as: uv run python -m last_seen)
```

## How to play

The map is a 40 × 25 grid. Each key press is one turn: you act, then the guards and cameras act.

| Key | Action |
|---|---|
| Arrows / WASD | move one tile (into a wall or a guard: rejected, the turn does not pass) |
| Space | wait one turn |
| Tab | debug view |
| G | switch the chase algorithm (A* ↔ Greedy) |
| L | Algorithm Lab |
| R | restart |
| Esc | back to the menu |
| F11 or Cmd+F / Ctrl+F | fullscreen on/off (you can also resize the window) |

- Walk onto `$` to take the treasure; walk onto the exit with it to win.
- A guard that walks onto your tile catches you. Standing next to a guard is safe.
- Guards see a 90° cone (range 5), cameras a 60° cone (range 6); walls block sight.
  You see 360° (range 6); everything else is under a grey fog.
- **Hiding spots** (wardrobes): step in while nobody sees you and you are invisible.
  If someone sees you step in, you are exposed and they will come and get you.
- A guard you cannot see yet but that is close to you **glows** red (cameras: yellow).
- A guard that sees you **chases** (runs 2 tiles/turn). When it loses you it **searches**
  the tiles where you could be (belief state) for up to 15 turns, then **returns** to its route.
- A camera that sees you raises the **alarm**: the 2 guards nearest by walking distance run
  to your position.

## Debug view (Tab)

Removes the fog and shows each guard's and camera's vision, the tiles each guard's last
search expanded (light = early, dark = late), each guard's planned path and target, and the
belief state (cyan) with this turn's added (green dot) and removed (pink cross) tiles. The
panel lists every guard's state, target, algorithm and nodes expanded, plus a colour legend.

## Algorithm Lab (L)

The same map without guards. Search mode: left click = start, right click (or Ctrl+click) =
goal, `1/2/3` = A* / Greedy / BFS, `Space` = one expansion, `Enter` = run to the end,
`R` = reset, `N` = expansion numbers. The panel shows the frontier size, nodes expanded,
`g`, `h`, `f` of the current node and, at the end, the path cost and time. Belief mode (`B`):
left click = last-seen tile, right click = place an observer, `F` = rotate it,
`P` = PREDICT, `U` = UPDATE. The Lab runs **the same step generators** as the game.

## Algorithms and where they come from

| Algorithm | Lecture source | Used in the game | Why this algorithm |
|---|---|---|---|
| A\* (`core/search/astar.py`) | Searching.pdf, "Informed Search": A\* slides 96–108; admissible heuristics (h2 = Manhattan) 109–111; consistency 115 | chase (default), return to route, walking to a search target, building patrol loops | one known goal; with an admissible heuristic it returns a shortest path |
| Greedy Best-First (`core/search/greedy.py`) | Searching.pdf, best-first search 82, greedy search 86–95 | chase (if selected with G) | expands fewer nodes, but is not optimal — the comparison shows the difference |
| BFS (`core/search/bfs.py`) | Searching.pdf, "Uninformed Search": BFS 40–49, goal test on generation 79 | choosing a search target; choosing alarm responders | the goal is a *condition* ("nearest belief tile", "nearest guards"), not one tile; BFS finds the nearest by walking distance |
| Belief state (`core/belief.py`) | SearchInComplexEnvs.pdf, slides 43, 56–62 (PREDICT / UPDATE, state estimation) | after a guard loses the player | the guards cannot observe the player: the environment is partially observable for them |

- All three searches share one interface (`neighbors`, `start`, `goal` → `SearchResult`) and
  are written once, as step generators that yield one event per expanded node.
- Heuristic: Manhattan distance. On a 4-connected grid with step cost 1 it never
  overestimates (admissible) and changes by at most 1 per step (consistent), so A\* with the
  goal test on expansion is optimal.
- Vision (cone + range + Bresenham line of sight) is geometry, not a search algorithm.
- Minimax / alpha-beta (AdversarialSearchGames.pdf) is **not** used: the guards do not
  search a tree of alternating moves; they plan paths and track an unseen player with a
  belief state.

## Experiments

```bash
uv run python -m last_seen.experiments.compare      # --map --pairs 300 --seed 465 --out docs/figures
uv run python -m last_seen.ui.screenshots           # poster screenshots, headless
```

300 random reachable start–goal pairs on the main map (seed 465):

| Algorithm | Mean nodes expanded | Mean path cost | Optimal paths | Mean cost / optimal |
|---|---:|---:|---:|---:|
| A\* | 44.9 | 22.29 | 100% | 1.000 |
| Greedy Best-First | 39.2 | 24.62 | 61% | 1.089 |
| BFS | 294.5 | 22.29 | 100% | 1.000 |

A\* expands 6.6× fewer nodes than BFS and is still optimal; Greedy expands 13% fewer than A\*
but its path is longer than optimal in 39% of the pairs. Charts, `results.csv` and
`summary.md` are in [`docs/figures/`](docs/figures/).

## Solver: the map is provably solvable

```bash
uv run python -m last_seen.tools.solve [map]
```

If the player is never seen, guards only patrol and cameras only sweep, so the world does
not depend on the player. The solver records that world once (a real game in "ghost" mode)
and runs BFS over (turn, position, has treasure, hidden). On the main map it finds a
**118-turn** solution (the shortest route ignoring guards is 50 moves); walking the shortest
route without waiting gets you caught. A test replays the solution in the real game and
expects a win.

## Tests

```bash
uv run pytest -q                                   # 160+ tests, a few seconds
uv run ruff check . && uv run ruff format --check .
```

The tests prove every game rule (turn order, capture during a 2-tile run, hiding, alarm,
search and give-up), the algorithms (A\* = BFS cost on many pairs, Greedy suboptimal on a
crafted map, identical step-by-step and one-shot runs), the belief invariant, the solver,
the map requirements, and that `core` never imports pygame. UI tests run headless.

## Project structure

```
src/last_seen/
  config.py            every number and colour
  core/                game logic, no pygame (a test enforces it)
    grid.py mapfile.py geometry.py vision.py
    search/            base.py astar.py greedy.py bfs.py
    belief.py actors.py cameras.py alarm.py guard_ai.py
    game.py            GameState.step(): the turn order
    solver.py lab.py
  experiments/compare.py
  tools/solve.py
  ui/                  pygame-ce: app.py board.py overlays.py panel.py assets.py text.py
    scenes/            menu.py game_scene.py lab_scene.py
assets/maps/main.txt   the 40 x 25 map
docs/                  build guide, progress log, study guide, figures, poster/
scripts/make_submission.sh   tests + lint, then the source zip in dist/
tests/                 core/ and ui/ tests, small test maps
```

## Submission

What we submit to WebOnline ("Final Source Code and Poster", due 29 December 2026, 23:55):

- **Source code:** `dist/LastSeen_SENG465_source.zip`, a `git archive` of the final tagged commit.
  `scripts/make_submission.sh` runs the tests and the linter first, then builds it.
- **Poster:** `docs/poster/LastSeen_SENG465_Poster.pdf`, made from the instructor's A0 template
  (the editable `.pptx` is next to it). Every number on it comes from `docs/figures/`.

```bash
scripts/make_submission.sh     # -> dist/LastSeen_SENG465_source.zip
```

## Credits

- Art: the game draws every tile and character with simple shapes. `ui/assets.py`
  (`SpriteBank`) can also load Kenney's CC0 "Top-down Shooter" sprites
  (https://kenney.nl/assets/top-down-shooter) from `assets/sprites/`; the submitted version
  does not include them.
- Course slides: Dr. Bilgin Avenoğlu, SENG 465.
