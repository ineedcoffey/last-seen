# Progress

One line per finished task (build guide, Part 2). Decisions not covered by the design are noted below.

## Tasks
- Task 0: complete — project skeleton (uv, Python 3.15, pygame-ce 2.5.8, matplotlib, pytest, ruff), `Config`.
- Task 1: complete — `Grid`, `Tile`, N/E/S/W neighbours, player/guard neighbour functions, Manhattan/Euclid.
- Task 2: complete — map loader with `GuardSpec`, `CameraSpec`, `Level`, `MapFormatError` (line numbers); route connectivity check follows in Task 4.
- Task 3: complete — Bresenham line of sight, angles (0=E, 90=S), cone test, `visible_tiles`.
- Task 4: complete — A*, Greedy Best-First and BFS as step generators with one interface; `route_loop`; map route connectivity check; greedy trap map (A* 16 vs Greedy 18).
- Task 5: complete — `BeliefState` with PREDICT/UPDATE and per-turn added/removed markers; invariant tested on a 300-turn random walk.
- Task 6: complete — `Player`, `Guard`, `Camera` data classes; camera sweep, clamped aim (0/360 wrap), view from the eye tile.
- Task 7: complete — `nearest_guards` (one BFS, walking distance, ties by id), `choose_search_target` (BFS to belief), `plan_path`, `next_patrol_tile`.

## Decisions
- Python 3.15: newest version with pygame-ce 2.5.8 macOS wheels (universal2, includes arm64) and matplotlib arm64 wheels.
- uv installed with Homebrew (approved by Baran).
- Ruff rules: E, F, W, I, B, UP, SIM (line length 100).
- `.superpowers/` added to `.gitignore` (agent scratch folder).
- ruff excludes `docs/` (newer ruff formats Python blocks inside Markdown; the build guide must stay unchanged).
