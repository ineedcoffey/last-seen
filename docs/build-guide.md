# Last Seen — Build Guide (Design + Implementation Plan)

> **For agentic workers (Claude Code):** Read this whole file before writing any code. Part 1 is the design: what to build and why. Part 2 is the plan: build it task by task, in order. Steps use checkbox (`- [ ]`) syntax. If the superpowers plugin is installed, use superpowers:executing-plans; otherwise follow the tasks yourself in order.

Date: 2026-12-18 · Owner: Ali Baran Gündoğan (team: Senanur Çinkil, Berkay Bostan, Ali Baran Gündoğan)

---

## Part 0 — How to work on this project

- **Talk to Baran in Turkish**, in short, plain sentences. Explain any term he may not know in one line.
- **Code, comments, commit messages, README and in-game text are English.** `docs/STUDY_GUIDE.md` is Turkish.
- Build the tasks in Part 2 in order. Do not ask for approval between tasks; Baran wants the whole game built in one go. After each task, write Baran a 2–4 sentence Turkish summary: what was built, which files, what the tests prove.
- **Ask Baran before:** installing system software (Homebrew, uv, gh), running anything with `sudo`, creating the GitHub repo, or deleting files you did not create.
- After every task: run `uv run pytest -q` and `uv run ruff check . && uv run ruff format --check .`; both must pass. Then update `docs/progress.md` (one line per finished task) and commit.
- Commits: Conventional Commits in English, small and meaningful, e.g. `feat(core): add A* search with step generator`, `test(core): cover camera angle wrap-around`, `docs: write study guide`. Commit on `main`. Tag `v1.0.0` at the end.
- If your context runs out or a new session starts: read this file and `docs/progress.md`, then continue from the first unfinished task.
- The old GitHub repo of this project must **not** be opened, read, or copied. This is a clean rebuild.
- Course slides may be in `docs/lectures/` (git-ignored, never committed). Read them when you write slide references. If a PDF is missing, cite the file and section names given in this guide.

---

# Part 1 — Design

## 1. Purpose and context

- Course: SENG 465 — Artificial Intelligence in Game Programming, Çankaya University, Dr. Bilgin Avenoğlu. The project is 30% of the grade.
- Syllabus rules: group of exactly 3; the game must use an algorithm taught in class; a GUI is optional but scores higher; any language.
- **Final deadline: 29 December 2026, 23:55.** Upload to WebOnline "Final Source Code and Poster": a source-code **zip** and a **poster PDF** (made later from the instructor's pptx template; the poster is out of scope for this guide, but this build must produce the charts and screenshots the poster will use).
- **The final presentation is an oral exam on the running product.** The instructor questions each member one by one about the whole project. "I didn't write that part" is not accepted. Therefore every line must be readable and explainable, every algorithm must be correct and visibly demonstrable, and every design choice must map to the lecture slides.
- A turn-based demo was shown on 1 December. Baran's laptop was wiped, so the project is rebuilt from scratch with a bigger map, assets, all planned features, and a study guide.

## 2. Goals, non-goals, anti-goals

**Goals**
- The algorithms (A*, Greedy Best-First, BFS, belief state) are hand-written, correct, tested, and visible on screen.
- The link to the lecture topics is explicit (in code docstrings, README and study guide).
- The game is playable from start to finish, demanding but solvable, and the solvability is proven by a solver.
- Algorithms are measured and compared with charts.
- The team can learn the whole codebase from `docs/STUDY_GUIDE.md` before the exam.

**Non-goals:** real-time or pixel movement; multiplayer; sound; Godot/Unity; multiple levels; difficulty selection; score system; doors that open and close; Tiled editor.

**Anti-goals (a failure even if the game runs)**
- Algorithms from a library (no pathfinding packages, no `networkx`, nothing similar).
- Code the team cannot read and explain.
- A pretty game whose algorithms are wrong.
- Game logic that depends on Pygame and therefore cannot be tested.

## 3. Game rules

### 3.1 Map and tiles
- A rectangular grid of **40 × 25** tiles (including the outer wall border).
- Tile types: wall `#`, floor `.`, start `P`, treasure `$`, exit `E`, hiding spot `H`.
- Coordinates: `(x, y)`, x = column, y = row, y grows downward. Movement is 4-directional; every step costs 1.
- If a map has no `E`, the exit is the start tile.
- Theme: an indoor building with a treasure, the same as the demo. The player is a thief.

### 3.2 Player actions (one per turn)
- Move one tile up/right/down/left, or wait.
- The player cannot move into a wall or onto a tile where a guard stands. An illegal move is rejected: **the turn does not advance**.
- Walking onto `$` picks up the treasure automatically.
- Walking onto `H` means entering the hiding spot; walking off it means leaving.

### 3.3 Turn order (exact)
`GameState.step(action)`:
1. Reject the action if the game is over or the move is illegal (return `False`, nothing changes).
2. `turn += 1`; clear this turn's event list; if a belief state exists, call `belief.begin_turn()`.
3. Move the player. Pick up the treasure if on `$`. Leaving `H` clears `hidden`. Stepping onto `H` from another tile sets `entered_hide_this_turn` (and `hidden = False` until step 7 decides). Waiting on `H` keeps the current hiding status.
4. **Win check:** the player stands on the exit with the treasure → status `WON`, return `True`.
5. If a belief state exists: `belief.predict(grid)` (the player may have moved one tile).
6. **Perceive** (section 3.12).
7. Hiding resolution: if the player entered `H` this turn and was not detected in step 6, set `hidden = True`; otherwise the player is *exposed* on that tile.
8. **Guard phase:** guards act in id order (section 3.6). A guard moves up to its speed; after **every single step**, if it stands on the player's tile → status `LOST`, return `True`.
9. **Camera phase:** every camera that is not tracking sweeps one step (section 3.7).
10. **Perceive** again.
11. Capture check (a guard on the player's tile → `LOST`).
12. End of turn: end the alarm if no responder is still responding; if no guard is in `CHASE` or `SEARCH`, drop the team's belief state and last-seen position.
13. Return `True`.

`GameState.__init__` runs one perceive (turn 0) so the first frame is correct.

### 3.4 Win and lose
- **Win:** stand on the exit while carrying the treasure.
- **Lose:** a guard enters the player's tile. Standing next to a guard is not capture.
- A running guard moves 2 tiles; capture is checked after each tile, so it cannot jump over the player.
- On win or lose the UI shows a message; `R` restarts.

### 3.5 Vision
- Guards and cameras see a **cone** in the direction they face. The player sees **360°**.
- Range uses Euclidean distance between tile centers: `sqrt(dx² + dy²) <= range`.
- Cone test: the absolute angle between the facing direction and the direction to the target tile is `<= fov / 2`. The observer's own tile is always visible.
- **Line of sight:** walls block vision. A tile is visible only if no wall lies strictly between observer and target on the Bresenham line between them. Hiding spots do not block vision.
- A guard faces the direction of its last step (one of N/E/S/W). A guard that has not moved keeps its facing.
- Angle convention everywhere: degrees in `[0, 360)`, `0 = east, 90 = south, 180 = west, 270 = north` (screen y grows downward).
- Vision is geometry, **not** a search algorithm. The study guide must say this.

### 3.6 Guards
Each guard is in one of four states:

| State | Behaviour | Speed (tiles/turn) | Path algorithm |
|---|---|---|---|
| `PATROL` | Walks its route loop (waypoints, repeated forever). | 1 | Route loop precomputed with A* at load time |
| `CHASE` | Moves toward the player's current known position. | 2 | Chase algorithm (A* by default, Greedy if selected) |
| `SEARCH` | Lost the player; searches the belief state. | 2 | BFS picks the target tile, A* walks there |
| `RETURN` | Gave up; walks back to the route tile it left from. | 1 | A* |

Decision at the start of each guard's move (uses the results of perceive step 6):
1. If the guard sees the player → `CHASE`, target = player position.
2. Else if the guard is an alarm responder and a camera sees the player → `CHASE`, target = player position (reported by the camera).
3. Else if the guard was in `CHASE` → `SEARCH` with `search_turns = 0`.
4. In `SEARCH`: if `search_turns >= SEARCH_TURNS` (15) or the belief is empty → `RETURN` and stop responding to the alarm. Otherwise keep or choose a target tile (section 3.9) and move; `search_turns += 1` once per turn.
5. In `RETURN`: when the guard reaches its resume tile → `PATROL` from that point of the loop.
6. In `PATROL`: advance along the route loop.

- A guard that sees the player does **not** raise an alarm; only that guard chases.
- Guards never walk through hiding tiles. Exception: if the player is *exposed* on a hiding tile, that one tile becomes walkable for guards (they come and catch the player).
- Guards may share a tile with each other (prevents deadlocks in 1-wide corridors).
- When a guard leaves `PATROL`, it remembers its loop index (`resume_index`) so `RETURN` goes back to where it left.
- Each guard keeps the `SearchResult` of its last path computation this turn (`last_search`) and, while searching, of its BFS target choice (`last_target_search`). Debug mode and the panel read these.

### 3.7 Cameras
- A camera is **mounted on a wall tile** and faces one open side (`N/E/S/W`). It is drawn at the edge of that wall tile, on the facing side — not in the middle of the wall. Its *eye tile* is the floor tile in front of the wall (`wall + facing direction`); vision is computed from the eye tile.
- A camera never turns 360°. Its sweep limits are offsets from its facing direction, `sweep_min..sweep_max` in degrees, both within `[-90, 90]`. Every camera's limits are chosen to watch something sensible in the map: a corridor, a doorway, the vault entrance.
- **Sweep:** each turn the offset moves by `step` in the current direction; at a limit it clamps and reverses. A camera starts at `sweep_min` moving toward `sweep_max`.
- **Tracking:** while a camera sees the player, it stops sweeping and follows the player. During every perceive, a tracking camera first aims at the player (offset = signed angle to the player relative to its facing, clamped to its sweep limits), then checks visibility. If the player is outside its limits, range, or line of sight, the camera loses the player, stops tracking, and resumes sweeping from its current offset.
- A camera cannot catch the player. It only raises the alarm.
- Camera FOV is 60° by default; a map may override it per camera.

### 3.8 Alarm
- A camera that sees the player while no alarm is active **raises the alarm** at the player's position.
- The **2 guards nearest to the alarm point by walking distance** (not air distance) become responders. Find them with **one BFS from the alarm point** over guard-walkable tiles; collect guards in the order BFS reaches their tiles; ties by guard id; unreachable guards are skipped (there may be fewer than 2).
- Responders **run**. While a camera sees the player they `CHASE` the player's current position.
- When the camera loses the player, responders go to the last-seen position and search around it (belief state, `SEARCH`). After `SEARCH_TURNS` turns (or an empty belief) they `RETURN` to their routes and stop responding.
- The alarm ends when no responder is still responding.
- Guards that were not called keep patrolling during the alarm.
- If a camera sees the player again during an active alarm, the existing responders chase again; no new responders are called.

### 3.9 Belief state (team knowledge)
Source: SearchInComplexEnvs.pdf, slides 43 and 56–60 (belief states, PREDICT / UPDATE in partially observable environments).

**Adaptation:** in the slides the agent does not know its *own* state. Here the guards do not know the *player's* position. The logic is the same: predict, observe, update.

- The guard team shares one `Knowledge` object: `last_seen`, `seen_now`, `belief`.
- **Seen:** whenever any guard or camera detects the player, `last_seen = player position`, `seen_now = True`, and the belief is dropped (`None`).
- **Start:** when nobody detects the player, a last-seen position exists, and some guard is in `CHASE` or `SEARCH`, the belief starts as `b = {last_seen}`.
- **PREDICT** (once per turn, after the player's move): add every player-walkable neighbour of every tile in `b` (floor, `$`, `E`, `P`, and `H` — not walls).
- **UPDATE** (in every perceive): remove every tile that any guard or camera sees *without* seeing the player there. A hiding tile in view counts as empty and is removed: this is how a hidden player fools the guards.
- **Invariant:** while the player is unseen, the player's real tile is always in `b` — except on purpose when the player is hidden.
- **Acting on it:** a searching guard picks its target with **BFS from its position** over guard-walkable tiles, goal test "tile is in `b` and not reserved by another searching guard"; if no free tile exists it may share. It walks there with **A***. It picks a new target when it arrives or when its target leaves `b`. Because BFS never enters hiding tiles, guards never search inside them.
- End: seen again → `CHASE`; belief empty or `SEARCH_TURNS` passed → `RETURN`.
- For debug display, the belief records the tiles added by the last PREDICT and removed by the UPDATEs of the current turn.

### 3.10 Hiding
- The player on a hiding tile is invisible **only if nobody saw the player enter it** (decided in turn step 7).
- If someone saw the player enter, the player is *exposed*: still visible, the tile becomes the chase target, guards may step onto it and catch the player.
- A hidden player is never detected. Guards look at the tile, think it is empty, and remove it from the belief.

### 3.11 Sensing (early warning)
- For every guard or camera the player cannot currently see: if the Euclidean distance from the player to it (camera: its eye tile) is `<= its vision range + SENSE_MARGIN` (1), draw a coloured glow on its tile — reddish for guards, yellowish for cameras. Walls do not block sensing. Purpose: the player is always warned before being seen.

### 3.12 Perceive (exact)
1. Tracking cameras aim at the player (section 3.7).
2. Compute every guard's and camera's visible tile set.
3. The player is *detectable* unless `hidden`. Each observer whose set contains the player's tile detects the player.
4. Update `Knowledge` (section 3.9); a camera detection may raise the alarm (section 3.8); cameras that detect start or continue tracking, others that were tracking lose the player.
5. If a belief exists: UPDATE with the union of all observer sets minus the player's tile if the player was detected.
6. Store the observer sets (for drawing and the panel). Add events such as `"g2 spotted the player"`, `"c1 raised the alarm: g3, g1 respond"`, `"g1 lost the player, searching"`, `"g1 gave up, returning"`.

### 3.13 Fog
- Tiles the player cannot see right now are drawn under a light grey fog. Guards, cameras, cones and everything dynamic are hidden there.
- The static layout (walls, floor, treasure, exit, hiding spots) stays faintly visible under the fog, like a floor plan the thief studied (`FOG_SHOWS_LAYOUT = True`). *(Claude's call: a fully blank 40×25 map is unplayable with a 6-tile view; set the flag to False to hide the layout.)*

### 3.14 Debug mode (`Tab`)
- Removes the fog and shows:
  - every guard's and camera's vision cone (tinted tiles; guards red, cameras yellow),
  - the tiles expanded by each guard's last search, coloured by **expansion order** (light = early, dark = late),
  - each guard's planned path as a line in that guard's colour,
  - belief tiles in a clear colour (not the demo's purple), with this turn's added and removed tiles marked differently,
  - a colour legend in the panel.
- The demo's debug view confused the team. Keep the debug view simple and readable; the legend must explain every colour.

### 3.15 Info panel (right side)
- Always: title, turn number, elapsed time (mm:ss), treasure yes/no, alarm on/off (and responders), chase algorithm, the last 5 events, the controls.
- Debug mode only: one row per guard — id (in its colour), position, state (`*` = alarm responder), target, algorithm of the last search, nodes expanded this turn; belief size `|b|` with `+added / −removed` this turn; the colour legend. (Guard details appear only in debug mode, otherwise the panel would defeat the fog.)

### 3.16 Chase algorithm selection
- `CHASE` paths use A* or Greedy Best-First. Choose on the main menu or press `G` in game. Patrol, return and search walking always use A*; search target choice always uses BFS.

### 3.17 Algorithm Lab (`L` from the menu or the game)
A separate scene on the same map, without guards, to show algorithms step by step.
- **Search mode:** left click = start, right click (or Ctrl+click) = goal. `1/2/3` = A* / Greedy / BFS. `Space` = one expansion. `Enter` = run to the end. `R` = reset the run. `N` = toggle expansion-order numbers.
  - Draw frontier tiles, explored tiles (gradient by order), the node expanded in the last step (outline), and the final path.
  - Panel: algorithm, steps, frontier size, nodes expanded, and for the current node `g`, `h`, `f` (A*), `h` (Greedy), depth (BFS). When finished: path cost and time in ms.
  - The Lab runs **the same step generators** the game uses (section 4), so what the exam sees is the real code.
- **Belief mode (`B` toggles):** left click = last-seen tile (`b = {tile}`), right click = place an observer, `F` = rotate the observer, `P` = PREDICT, `U` = UPDATE with what the observer sees. Show `|b|`, added and removed tiles.
- `Esc` returns to the menu.

### 3.18 Main menu and controls
- Menu: Start game · Chase algorithm: A* / Greedy · Algorithm Lab · Quit.
- Game: arrows or WASD = move, `Space` = wait, `Tab` = debug, `G` = switch chase algorithm, `L` = Lab, `R` = restart, `Esc` = menu.
- UI text is English. The game is deterministic: no randomness anywhere in gameplay.

### 3.19 Config values (`src/last_seen/config.py`)

| Name | Value | Meaning |
|---|---|---|
| `GUARD_FOV_DEG` | 90 | guard cone width |
| `GUARD_RANGE` | 5 | guard vision range (tiles) |
| `CAMERA_FOV_DEG` | 60 | default camera cone width |
| `CAMERA_RANGE` | 6 | camera vision range |
| `PLAYER_RANGE` | 6 | player vision range (360°) |
| `WALK_SPEED` | 1 | `PATROL`, `RETURN` |
| `RUN_SPEED` | 2 | `CHASE`, `SEARCH` |
| `SEARCH_TURNS` | 15 | turns before a searching guard gives up |
| `SENSE_MARGIN` | 1 | sensing radius = range + margin |
| `ALARM_RESPONDERS` | 2 | guards called by a camera alarm |
| `CHASE_ALGORITHM` | `"astar"` | `"astar"` or `"greedy"` |
| `FOG_SHOWS_LAYOUT` | `True` | see 3.13 |
| `SOLVER_MAX_TURNS` | 300 | solver horizon |
| `TILE_SIZE` | 28 | pixels per tile (window 1440 × 700 with the panel) |
| `PANEL_WIDTH` | 320 | pixels |
| `FPS` | 60 | |
| `COLORS` | dict | every UI colour, one place |

`SEARCH_TURNS = 15` is Claude's choice: in the demo's small map the search ended after about 2 tiles and could not be shown; on the bigger map 15 running turns make the search clearly visible.

## 4. Algorithms

All hand-written. Every algorithm shares one interface so they are interchangeable and comparable.

| Algorithm | Lecture source | Used in the game when | Why this algorithm |
|---|---|---|---|
| A* | Searching.pdf, "Informed Search" (A*; Manhattan = h2 of the 8-puzzle example) | chase (default), return, search walking, route loops | single known goal; optimal with an admissible heuristic |
| Greedy Best-First | Searching.pdf, "Greedy search" | chase (if selected); comparison | fewer expansions, not optimal — shows the difference to A* |
| BFS | Searching.pdf, "Uninformed Search" | search target choice; alarm responder choice | the goal is a *condition* ("first tile in the belief", "first guard"), not a tile; one BFS finds the nearest by walking distance |
| Belief state | SearchInComplexEnvs.pdf, slides 43, 56–60 | after the player is lost | the environment is partially observable for the guards |

**Common interface**
- Input: `neighbors: Callable[[Pos], Iterable[Pos]]`, `start: Pos`, `goal`.
- Output: `SearchResult(algorithm, path, expanded, cost, time_ms)`; `expanded` is the expansion order (ziyaret sırası).
- Each algorithm is written **once**, as a step generator that yields one `SearchEvent` per expansion and returns the `SearchResult`. The plain function (`astar(...)`) drains the generator. The game, the Lab and the experiments all call the same generator.

**Exact behaviour**
- Neighbour order is fixed: N, E, S, W.
- Start equals goal → path `(start,)`, cost 0, no expansions.
- No path → `path = None`, `cost = None`.
- **A***: graph search; priority `(f, h, insertion counter)` with `f = g + h`, `h = Manhattan`; skip stale queue entries; goal test when a node is **expanded** (popped), which keeps A* optimal. Manhattan never overestimates on a 4-connected unit-cost grid → admissible (and consistent) → A* returns a shortest path.
- **Greedy Best-First**: graph search with a closed set; priority `(h, insertion counter)`; goal test on expansion. Not optimal.
- **BFS**: FIFO queue, visited set; **goal test when a node is generated** (early goal test; valid because every step costs 1). `goal` may be a position or a predicate.
- `time_ms` is measured with `time.perf_counter()` around draining the generator.

**Not used: minimax / alpha-beta** (AdversarialSearchGames.pdf). The guards do not search a game tree of alternating moves; they plan paths with search and handle the unknown player position with a belief state. The study guide must explain this choice, because the instructor may ask.

## 5. The map

### 5.1 File format (`assets/maps/main.txt`)
```
; comments start with ';' (never '#', which is a wall)
[grid]
########################################
#P.....#...                           ...
...
[guards]
; id = waypoints (x,y), the loop returns to the first one
g1 = 5,3 15,3 15,8 5,8
[cameras]
; id = wall:x,y facing:N|E|S|W sweep:min..max step:deg [fov:deg]
c1 = wall:20,0 facing:S sweep:-40..40 step:10
c2 = wall:0,12 facing:E sweep:-30..30 step:15 fov:50
```
Validation errors raise `MapFormatError` with the line number: non-rectangular grid; border not all walls; not exactly one `P` and one `$`; more than one `E`; a waypoint on a wall or `H`; consecutive waypoints (and last → first) not connected for guards; a camera wall tile that is not `#`; a camera eye tile that is not walkable; sweep limits outside `[-90, 90]` or `min > max`; `step <= 0`; duplicate ids.

### 5.2 Design requirements for the main map (40 × 25)
- A believable building: entrance (start), corridors, at least 4 offices/rooms, a vault room with the treasure, and an exit. A separate exit on another side is Claude's call (it turns the heist into a route, not a round trip).
- 4–5 guards with patrol routes on key corridors and the vault approach; at least one guard near the vault. Routes and their lengths create **timing windows**.
- 3–4 wall-mounted cameras watching corridors, doorways and the vault entrance; sensible sweeps (no camera stares into a wall; no huge sweeps).
- At least 6 hiding spots, mostly in offices, at least 2 near the vault route, none on a guard route.
- At least 2 distinct routes to the vault.
- Every non-wall tile reachable from the start.
- **Solvable but demanding:** the solver (5.3) finds a solution within `SOLVER_MAX_TURNS`; walking the shortest route without waiting is **not** safe; the solution needs waiting or detours (aim for 1.5–3× the shortest route length). It should not feel like "just wait until the guard turns around" every time: mix patrol timing, camera sweeps and hiding.

### 5.3 Solver (proof of solvability)
If the player is never detected, guards only patrol and cameras only sweep, so the world is deterministic and independent of the player. The solver uses this:
1. `build_timeline(level, cfg, turns)`: run a real `GameState` in **ghost mode** (the player is never detected and never captured; the player always waits) and record per turn `t`: tiles seen by any observer at the end of the turn (`visible[t]`, `t = 0` is the initial perceive), tiles guards stepped on during turn `t` (`guard_steps[t]`), guard positions at the end of turn `t` (`guard_end[t]`).
2. `solve(level, cfg, max_turns)`: BFS over states `(t, pos, has_treasure, hidden)`. A move to `p` in turn `t+1` is allowed if: `p` is walkable and not in `guard_end[t]`; the player is hidden after the move (entering `H` with `p ∉ visible[t]`, or staying on the same `H` while hidden) **or** `p ∉ visible[t]` and `p ∉ visible[t+1]`; and `p ∉ guard_steps[t+1]`. Goal: on the exit with the treasure.
3. `naive_route_is_safe(level, cfg)`: walk the A* shortest route start → treasure → exit without waiting and check it with the same rules.

The end-to-end test replays the solver's actions in a real `GameState` and expects `WON`. This proves that the solver and the game engine agree.

## 6. Experiments and figures

`uv run python -m last_seen.experiments.compare` (options `--map`, `--pairs 300`, `--seed 465`, `--out docs/figures`):
- Sample reachable start–goal pairs of guard-walkable tiles with a fixed seed.
- Run A*, Greedy and BFS on every pair. Write `results.csv` with `pair_id, start, goal, algorithm, nodes_expanded, path_cost, optimal_cost, time_ms`.
- Figures (PNG, 200 dpi, one consistent colour per algorithm, titles that state the finding):
  1. `nodes_expanded.png` — mean nodes expanded per algorithm,
  2. `nodes_vs_distance.png` — nodes expanded vs optimal path length (binned means),
  3. `path_quality.png` — Greedy path cost / optimal cost, with the share of pairs where Greedy is suboptimal,
  4. `runtime.png` — mean time per search.
- `summary.md` — a table of the means, used by the study guide and the poster.

`uv run python -m last_seen.ui.screenshots` renders, headless, into `docs/figures/screens/`: normal play with fog, debug mode during a chase (expanded tiles and path), a search with belief tiles, a camera alarm, and the Lab showing A* and Greedy on the same start–goal pair.

## 7. Architecture

Two layers:
- **`core`** — all game logic, rules, vision and algorithms. **Never imports Pygame** (a test enforces this). Testable and measurable without a window.
- **`ui`** — Pygame-ce window, input and drawing. Reads `core` state; changes it only through `GameState.step()`, `set_chase_algorithm()` and the `LabSession` methods.

```
last-seen/
├── pyproject.toml · .python-version · uv.lock · README.md · CLAUDE.md · .gitignore
├── assets/
│   ├── maps/main.txt
│   └── sprites/            (only the PNGs used + LICENSE-kenney.txt)
├── docs/
│   ├── build-guide.md      (this file)
│   ├── progress.md
│   ├── STUDY_GUIDE.md
│   ├── figures/            (charts, results.csv, summary.md, screens/)
│   └── lectures/           (course PDFs, git-ignored)
├── scripts/make_submission.sh
├── src/last_seen/
│   ├── __init__.py · __main__.py · config.py
│   ├── core/
│   │   ├── grid.py  mapfile.py  geometry.py  vision.py
│   │   ├── search/ (__init__.py, base.py, astar.py, greedy.py, bfs.py)
│   │   ├── belief.py  actors.py  cameras.py  alarm.py  guard_ai.py
│   │   ├── game.py  solver.py  lab.py
│   ├── experiments/compare.py
│   ├── tools/solve.py      (prints the solver's solution)
│   └── ui/
│       ├── app.py  assets.py  board.py  overlays.py  panel.py  screenshots.py
│       └── scenes/ (menu.py, game_scene.py, lab_scene.py)
└── tests/
    ├── conftest.py · maps/ (small test maps)
    ├── core/test_*.py
    └── ui/test_smoke.py
```

## 8. Visuals

- Use **Kenney "Top-down Shooter"** (CC0, https://kenney.nl/assets/top-down-shooter): modern indoor tiles, furniture and people seen from above. Pick floor, wall, player (a civilian or "hitman" figure), guards (police/soldier figures), hiding spots (furniture such as a wardrobe or crates), exit (a door), treasure (a crate, safe or chest; if none fits, draw a gold icon).
- Try to download the zip from the page; if that fails, ask Baran to download it and unzip it into `assets/vendor/` (git-ignored). Copy **only the sprites used** into `assets/sprites/` with Kenney's license file.
- Sprites are rotated to the actor's facing. Cameras are drawn as a small device at the edge of their wall tile, on the facing side (draw it with shapes if the pack has none).
- Every sprite has a shape fallback (`SpriteBank.get()` returns `None` → draw shapes). The game must run even without the sprite folder.
- Guards get distinct outline colours, reused for their path lines and panel rows.

## 9. Engineering rules

- Python: the newest version for which the newest `pygame-ce` release has macOS arm64 wheels (check PyPI; pin it in `.python-version`). Package manager: **uv**.
- Dependencies: `pygame-ce`, `matplotlib`. Dev: `pytest`, `ruff`. Nothing else without a reason written in the commit message. No pathfinding libraries.
- Entry point: `uv run last-seen` (`[project.scripts] last-seen = "last_seen.__main__:main"`) and `uv run python -m last_seen`.
- Type hints on every function; short docstrings; comments say *why*. Docstrings of algorithm functions name their lecture source.
- Small functions, one responsibility per file.
- UI tests run headless with `SDL_VIDEODRIVER=dummy` (set in `tests/ui/conftest.py`).
- `.gitignore`: `.venv/`, `__pycache__/`, `dist/`, `assets/vendor/`, `docs/lectures/`, `.DS_Store`, `.pytest_cache/`, `.ruff_cache/`.

## 10. Deliverables of this build

1. GitHub repo `last-seen` (private) with the full history; Baran adds Senanur and Berkay as collaborators himself.
2. `README.md`: what the game is, team, requirements, install, run, controls, debug, Lab, tests, experiments, solver, project structure, algorithm table with slide sources, credits (Kenney CC0).
3. `docs/STUDY_GUIDE.md` (Turkish, see Task 17).
4. `docs/figures/`: charts, `results.csv`, `summary.md`, screenshots.
5. `dist/LastSeen_SENG465_source.zip` made by `scripts/make_submission.sh`.
6. Tag `v1.0.0`.

## 11. Approaches considered

- **Python + Pygame-ce (chosen):** the team used it in the demo; all logic is plain readable code; testable core. Visual polish comes from CC0 sprites.
- **Godot 4:** prettier and has an editor, but a new language (GDScript), logic split between code and editor settings, and a built-in A* (`AStarGrid2D`) that the instructor might suspect. Rejected because the oral exam needs readable, explainable code.

## 12. Left to the builder

Exact map layout (within 5.2); sprite choice (within section 8); colours; fonts; window details; event wording; Lab drawing details; scripted sequences for screenshots; chart styling (within section 6).

---

# Part 2 — Implementation Plan

**Goal:** Build "Last Seen", a turn-based stealth game whose guards use A*, Greedy Best-First, BFS and a belief state, with debug views, an Algorithm Lab, a solver-verified map, comparison charts and a Turkish study guide.

**Architecture:** Pure-Python `core` (rules, vision, algorithms, solver, Lab logic) with no Pygame; Pygame-ce `ui` that draws `core` state. Every search is one step generator used by the game, the Lab and the experiments.

**Tech stack:** Python (uv-managed), pygame-ce, matplotlib, pytest, ruff.

**Spec:** Part 1 of this file.

## Global constraints

- `core` never imports `pygame`.
- No pathfinding or graph libraries; every algorithm is hand-written.
- Neighbour order N, E, S, W everywhere; angles `0 = E, 90 = S, 180 = W, 270 = N`.
- Gameplay is deterministic (no randomness); experiments use seed 465.
- Config values exactly as in section 3.19.
- English code/comments/commits/UI; Turkish study guide and chat with Baran.
- Conventional Commits; tests and ruff pass before every commit.

## Review focus

1. A running guard passing *through* the player's tile during its 2-step move must capture (test in Task 8).
2. An illegal move (wall or guard tile) must not advance the turn, and the UI must not count it (tests in Task 8 and Task 12).
3. Two guards meeting in a 1-wide corridor must pass through each other without freezing (test in Task 8).
4. Unreachable goals: a belief region reachable only through hiding tiles, or an alarm with fewer than 2 reachable guards, must not crash; guards give up or fewer respond (tests in Task 7 and Task 8).
5. Cameras facing north must aim correctly across the 0°/360° wrap (test in Task 6).

---

### Task 0: Environment and project skeleton

**Files:**
- Create: `pyproject.toml`, `.python-version`, `.gitignore`, `README.md` (stub), `CLAUDE.md`, `docs/progress.md`, `src/last_seen/__init__.py`, `src/last_seen/__main__.py`, `src/last_seen/config.py`, `tests/conftest.py`, `tests/core/test_config.py`

**Interfaces:**
- Produces: `last_seen.config.Config` (frozen dataclass with every field of section 3.19, defaults as listed) and `last_seen.config.DEFAULT = Config()`; `last_seen.__main__.main() -> None` (for now prints `"Last Seen"`).

- [ ] **Step 1: Check the machine.** Run `git --version`, `uv --version`, `gh --version`. If one is missing, tell Baran in Turkish what it is and how to install it (Xcode Command Line Tools for git: `xcode-select --install`; Homebrew from https://brew.sh, then `brew install uv gh`) and wait. If `git config --global user.name` or `user.email` is empty, ask Baran for them.
- [ ] **Step 2: Create the project** with `uv init --package --name last-seen` in the existing folder (keep `docs/build-guide.md`), add `pygame-ce` and `matplotlib`, dev deps `pytest` and `ruff`; set the Python version (section 9); add the `last-seen` script entry; configure ruff (line length 100) and pytest (`testpaths = ["tests"]`).
- [ ] **Step 3: Write the failing test** `tests/core/test_config.py`:
```python
from last_seen.config import DEFAULT

def test_default_config_values():
    assert (DEFAULT.GUARD_FOV_DEG, DEFAULT.GUARD_RANGE) == (90, 5)
    assert (DEFAULT.CAMERA_FOV_DEG, DEFAULT.CAMERA_RANGE, DEFAULT.PLAYER_RANGE) == (60, 6, 6)
    assert (DEFAULT.WALK_SPEED, DEFAULT.RUN_SPEED, DEFAULT.SEARCH_TURNS) == (1, 2, 15)
    assert (DEFAULT.SENSE_MARGIN, DEFAULT.ALARM_RESPONDERS) == (1, 2)
    assert DEFAULT.CHASE_ALGORITHM == "astar"
```
- [ ] **Step 4: Run** `uv run pytest -q` → FAIL (no config). **Implement** `config.py`. **Run** → PASS.
- [ ] **Step 5: Write `CLAUDE.md`** (short: the rules of Part 0 and the Global constraints, the commands to run tests/lint/game) and `.gitignore` (section 9). `git init -b main`, first commit `chore: set up project skeleton`.

### Task 1: Grid

**Files:** Create `src/last_seen/core/__init__.py`, `src/last_seen/core/grid.py`; Test `tests/core/test_grid.py`

**Interfaces:**
- Produces:
  - `Pos = tuple[int, int]`
  - `class Tile(Enum)`: `WALL="#"`, `FLOOR="."`, `START="P"`, `TREASURE="$"`, `EXIT="E"`, `HIDE="H"`
  - `DIRS: dict[str, Pos] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}` (insertion order N, E, S, W)
  - `class Grid`: `__init__(rows: Sequence[str])`, `width`, `height`, `tile(p) -> Tile`, `in_bounds(p) -> bool`, `is_wall(p) -> bool` (out of bounds counts as wall), `walkable(p) -> bool`, `neighbors(p, *, allow_hide: bool = True, extra: frozenset[Pos] = frozenset()) -> list[Pos]` (walkable, N/E/S/W order; `H` only if `allow_hide` or in `extra`), `positions(tile: Tile) -> list[Pos]`, `walkable_positions() -> list[Pos]`
  - `NeighborFn = Callable[[Pos], Iterable[Pos]]`; `player_neighbors(grid) -> NeighborFn`; `guard_neighbors(grid, allowed_hide: frozenset[Pos] = frozenset()) -> NeighborFn`
  - `manhattan(a, b) -> int`, `euclid(a, b) -> float`, `direction_name(a, b) -> str` (adjacent tiles only)

- [ ] **Step 1: Write failing tests:** `test_dimensions` (rows `["#####","#.H.#","#####"]` → width 5, height 3); `test_out_of_bounds_is_wall`; `test_neighbors_order` (open 5×5 interior, `neighbors((2,2)) == [(2,1),(3,2),(2,3),(1,2)]`); `test_guard_neighbors_skip_hide_unless_allowed`; `test_manhattan_and_euclid` (`manhattan((0,0),(3,4)) == 7`, `euclid((0,0),(3,4)) == 5.0`); `test_direction_name` (`direction_name((1,1),(1,0)) == "N"`).
- [ ] **Step 2: Run** → FAIL. **Implement** `grid.py`. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add grid, tiles and neighbour functions`.

### Task 2: Map loader

**Files:** Create `src/last_seen/core/mapfile.py`, `tests/maps/tiny.txt`; Test `tests/core/test_mapfile.py`, helper `level_from(text: str) -> Level` in `tests/conftest.py`

**Interfaces:**
- Consumes: `Grid`, `Pos`, `Tile` (Task 1). The waypoint *connectivity* check needs search, so it is added in Task 4; this task validates everything else in 5.1.
- Produces:
  - `@dataclass(frozen=True) GuardSpec(id: str, route: tuple[Pos, ...])`
  - `@dataclass(frozen=True) CameraSpec(id: str, wall: Pos, facing: str, sweep_min: int, sweep_max: int, step: int, fov: int | None)` with property `eye -> Pos`
  - `@dataclass(frozen=True) Level(name: str, grid: Grid, start: Pos, treasure: Pos, exit: Pos, guards: tuple[GuardSpec, ...], cameras: tuple[CameraSpec, ...])`
  - `class MapFormatError(ValueError)`; `parse_level(text: str, name: str = "level") -> Level`; `load_level(path: Path) -> Level`

- [ ] **Step 1: Write failing tests:** `test_parse_minimal_level` (start, treasure, exit, one guard with 2 waypoints, one camera with `wall:4,0 facing:S sweep:-30..30 step:15` → `eye == (4,1)`); `test_missing_exit_means_start`; `test_comments_and_blank_lines`; `test_errors_have_line_numbers` (parametrized: non-rectangular row, border gap, two `P`, waypoint on wall, waypoint on `H`, camera wall not `#`, camera eye on wall, sweep `-100..0`, `min > max`, `step:0`, duplicate id) → each raises `MapFormatError` whose message contains `"line"`.
- [ ] **Step 2: Run** → FAIL. **Implement** `mapfile.py`. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): load and validate map files`.

### Task 3: Geometry and vision

**Files:** Create `src/last_seen/core/geometry.py`, `src/last_seen/core/vision.py`; Test `tests/core/test_geometry.py`, `tests/core/test_vision.py`

**Interfaces:**
- Produces:
  - `FACING_DEG: dict[str, int] = {"E": 0, "S": 90, "W": 180, "N": 270}`
  - `line_cells(a: Pos, b: Pos) -> list[Pos]` (Bresenham, both ends included)
  - `has_line_of_sight(grid: Grid, a: Pos, b: Pos) -> bool` (no wall strictly between)
  - `angle_to(a: Pos, b: Pos) -> float` (degrees `[0, 360)`)
  - `signed_angle_diff(a_deg: float, b_deg: float) -> float` (in `(-180, 180]`, `b - a`)
  - `in_cone(origin: Pos, facing_deg: float, fov_deg: float, rng: float, target: Pos) -> bool` (origin itself → `True`)
  - `visible_tiles(grid: Grid, origin: Pos, facing_deg: float | None, fov_deg: float, rng: float) -> frozenset[Pos]` (`facing_deg=None` = 360°; includes wall tiles that are in view, so fog can show them)

- [ ] **Step 1: Write failing tests:** `test_line_cells_endpoints` (`line_cells((0,0),(3,1))[0] == (0,0)`, `[-1] == (3,1)`, `len == 4`); `test_los_blocked_by_wall`; `test_los_adjacent_true`; `test_angle_to_cardinals` (E 0, S 90, W 180, N 270); `test_signed_angle_diff_wraps` (`signed_angle_diff(350, 10) == 20`, `signed_angle_diff(10, 350) == -20`); `test_cone_edges` (facing 0, fov 90: `(1,1)` at 45° → True; `(1,2)` → False); `test_range_is_euclidean` (range 5: `(3,4)` True, `(4,4)` False); `test_visible_360_open_room` (radius-2 disc in an open room has 13 tiles); `test_wall_blocks_tiles_behind_it`.
- [ ] **Step 2: Run** → FAIL. **Implement**. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add line of sight and vision cones`.

### Task 4: Search algorithms

**Files:** Create `src/last_seen/core/search/__init__.py`, `base.py`, `astar.py`, `greedy.py`, `bfs.py`, `tests/maps/open_20x12.txt`, `tests/maps/greedy_trap.txt`; Modify `mapfile.py` (route connectivity check); Test `tests/core/test_search.py`

**Interfaces:**
- Consumes: `Pos`, `NeighborFn`, `manhattan` (Task 1).
- Produces (all exported from `last_seen.core.search`):
  - `@dataclass(frozen=True) SearchEvent(expanded: Pos, added: tuple[Pos, ...], g: int | None, h: int | None)`
  - `@dataclass(frozen=True) SearchResult(algorithm: str, path: tuple[Pos, ...] | None, expanded: tuple[Pos, ...], cost: int | None, time_ms: float)` with properties `found -> bool`, `nodes_expanded -> int`
  - `SearchGen = Generator[SearchEvent, None, SearchResult]`
  - `run(gen: SearchGen) -> SearchResult` (drains, sets `time_ms`)
  - `astar_steps(neighbors, start, goal: Pos) -> SearchGen`, `astar(...) -> SearchResult`
  - `greedy_steps(neighbors, start, goal: Pos) -> SearchGen`, `greedy(...) -> SearchResult`
  - `bfs_steps(neighbors, start, goal: Pos | Callable[[Pos], bool]) -> SearchGen`, `bfs(...) -> SearchResult`
  - `STEPPERS: dict[str, Callable[..., SearchGen]] = {"astar": ..., "greedy": ..., "bfs": ...}`, `SEARCHES` (plain functions, same keys), `DISPLAY_NAMES = {"astar": "A*", "greedy": "Greedy Best-First", "bfs": "BFS"}`
  - `route_loop(neighbors, waypoints: Sequence[Pos]) -> tuple[Pos, ...]` (A* between consecutive waypoints and back to the first; raises `ValueError` if a leg has no path)

- [ ] **Step 1: Write failing tests:**
  - `test_astar_cost_and_valid_path` (on `open_20x12.txt` with an inner wall; cost equals the BFS cost; path starts at start, ends at goal, consecutive tiles adjacent and walkable)
  - `test_astar_matches_bfs_cost_on_many_pairs` (50 seeded pairs on `open_20x12.txt`: equal costs)
  - `test_greedy_is_suboptimal_on_trap` (`greedy_trap.txt`, crafted so `greedy.cost > astar.cost`)
  - `test_astar_expands_fewer_than_bfs_in_open_room` (`(1,1)` → `(18,10)` on an empty 20×12 room)
  - `test_start_equals_goal` (path `(s,)`, cost 0, `expanded == ()`) for all three
  - `test_unreachable` (path `None`, cost `None`) for all three
  - `test_bfs_predicate_goal_finds_nearest` (goal `lambda p: p in {(8,8), (3,1)}` from `(1,1)` → path ends at `(3,1)`)
  - `test_stepper_and_function_agree` (events' `expanded` sequence == `result.expanded`) for all three
  - `test_deterministic` (two runs → identical `expanded`)
  - `test_route_loop_returns_to_first_waypoint` and `test_unconnected_waypoints_raise_map_error` (in `test_mapfile.py`)
- [ ] **Step 2: Run** → FAIL. **Implement** per section 4 (A* priority `(f, h, counter)`, goal test on pop, skip stale; Greedy priority `(h, counter)` with closed set; BFS early goal test). Add the waypoint connectivity check to `parse_level` using `route_loop`. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add A*, Greedy and BFS as step generators`.

### Task 5: Belief state

**Files:** Create `src/last_seen/core/belief.py`; Test `tests/core/test_belief.py`

**Interfaces:**
- Consumes: `Grid`, `Pos` (Task 1).
- Produces: `class BeliefState`: `__init__(start: Pos)`; `tiles -> frozenset[Pos]`; `last_added -> frozenset[Pos]`; `last_removed -> frozenset[Pos]`; `begin_turn() -> None` (clears added/removed); `predict(grid: Grid) -> None` (adds player-walkable neighbours, records `last_added`); `update(seen_empty: Iterable[Pos]) -> None` (removes, accumulates `last_removed`); `reset(p: Pos) -> None`; `__len__`, `__contains__`, `is_empty() -> bool`.

- [ ] **Step 1: Write failing tests:** `test_predict_adds_open_neighbours` (`{(2,2)}` in an open room → 5 tiles, `last_added` has 4); `test_predict_includes_hide_excludes_walls`; `test_update_removes_seen`; `test_begin_turn_clears_markers`; `test_invariant_random_walk` (seed 465, 300 turns: random player moves, random observer tile sets that never contain the player's tile; after each `predict` + `update` the player's tile is in the belief).
- [ ] **Step 2: Run** → FAIL. **Implement**. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add belief state with predict and update`.

### Task 6: Actors and cameras

**Files:** Create `src/last_seen/core/actors.py`, `src/last_seen/core/cameras.py`; Test `tests/core/test_cameras.py`

**Interfaces:**
- Consumes: `CameraSpec`, `GuardSpec` (Task 2), `FACING_DEG`, `visible_tiles`, `angle_to`, `signed_angle_diff` (Task 3), `route_loop` (Task 4), `Config`.
- Produces:
  - `class GuardState(Enum)`: `PATROL`, `CHASE`, `SEARCH`, `RETURN`
  - `@dataclass Player(pos: Pos, has_treasure: bool = False, hidden: bool = False, entered_hide_this_turn: bool = False)`
  - `@dataclass Guard(id, pos, facing, loop: tuple[Pos, ...], loop_index: int, resume_index: int, state: GuardState, responding: bool, target: Pos | None, path: list[Pos], search_turns: int, last_search: SearchResult | None, last_target_search: SearchResult | None, sees_player: bool)`; `Guard.from_spec(spec, grid) -> Guard` (position = first waypoint; facing toward the next loop tile, `"S"` if none)
  - `@dataclass Camera(id, wall, facing, eye, sweep_min, sweep_max, step, fov, offset: float, direction: int, tracking: bool)`; `Camera.from_spec(spec, cfg) -> Camera` (offset = `sweep_min`, direction `+1`, fov = spec or `cfg.CAMERA_FOV_DEG`); property `angle -> float` (`(FACING_DEG[facing] + offset) % 360`)
  - in `cameras.py`: `sweep(cam: Camera) -> None`; `aim_at(cam: Camera, target: Pos) -> None` (clamped); `camera_view(cam: Camera, grid: Grid, cfg: Config) -> frozenset[Pos]`

- [ ] **Step 1: Write failing tests:** `test_eye_and_base_angle` (wall `(5,0)` facing S → eye `(5,1)`, angle 90 + offset); `test_sweep_bounces` (min −30, max 30, step 15: offsets after 6 sweeps `[-15, 0, 15, 30, 15, 0]`); `test_aim_clamps_to_limits`; `test_aim_wraps_for_north_facing` (eye `(5,5)` facing N, sweep −45..45: target `(8,2)` → offset 45; target `(2,2)` → offset −45; target `(5,1)` → offset 0); `test_camera_view_respects_los_range_cone`.
- [ ] **Step 2: Run** → FAIL. **Implement**. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add actors and wall-mounted cameras`.

### Task 7: Alarm and guard decisions

**Files:** Create `src/last_seen/core/alarm.py`, `src/last_seen/core/guard_ai.py`; Test `tests/core/test_alarm.py`, `tests/core/test_guard_ai.py`

**Interfaces:**
- Consumes: `bfs`, `astar`, `SEARCHES` (Task 4), `BeliefState` (Task 5), `Guard`, `GuardState` (Task 6).
- Produces:
  - `nearest_guards(neighbors: NeighborFn, source: Pos, guard_positions: Mapping[str, Pos], k: int) -> list[str]` (one BFS from `source`; order of reaching; ties by id; unreachable skipped)
  - `choose_search_target(guard: Guard, belief: BeliefState, reserved: set[Pos], neighbors: NeighborFn) -> tuple[Pos | None, SearchResult]` (BFS predicate goal: in belief and not reserved; retry without `reserved` if none)
  - `plan_path(algorithm: str, neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchResult`
  - `next_patrol_tile(guard: Guard) -> Pos`

- [ ] **Step 1: Write failing tests:** `test_nearest_by_walking_not_air` (a wall makes the closer-by-air guard farther on foot; the other is chosen); `test_k_limits_result`; `test_unreachable_guard_skipped` (only 1 returned); `test_ties_by_id`; `test_search_target_is_nearest_belief_tile`; `test_search_target_avoids_reserved`; `test_search_target_none_when_belief_only_behind_hide` (belief tiles reachable only through `H` → `None`); `test_plan_path_uses_named_algorithm` (result `.algorithm == "greedy"`); `test_next_patrol_tile_cycles`.
- [ ] **Step 2: Run** → FAIL. **Implement**. **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add alarm responder choice and guard planning helpers`.

### Task 8: Game state and turn loop

**Files:** Create `src/last_seen/core/game.py`, test maps in `tests/maps/` as needed; Test `tests/core/test_game.py`, `tests/core/test_core_is_pygame_free.py`

**Interfaces:**
- Consumes: everything from Tasks 1–7, `Config`.
- Produces:
  - `class Status(Enum)`: `PLAYING`, `WON`, `LOST`
  - `class Action(Enum)`: `UP`, `RIGHT`, `DOWN`, `LEFT`, `WAIT` with property `delta -> Pos`
  - `@dataclass Knowledge(last_seen: Pos | None, seen_now: bool, belief: BeliefState | None)`
  - `class GameState`: `__init__(level: Level, cfg: Config = DEFAULT, *, ghost: bool = False)`; attributes `level, grid, cfg, turn, status, player, guards: list[Guard], cameras: list[Camera], knowledge, alarm_active: bool, alarm_responders: list[str], events: list[str], chase_algorithm: str, guard_steps_this_turn: set[Pos]`; methods `legal(action) -> bool`, `step(action) -> bool`, `set_chase_algorithm(name: str) -> None`, `player_view() -> frozenset[Pos]`, `observer_views() -> dict[str, frozenset[Pos]]` (from the last perceive), `sensed() -> list[tuple[str, str, Pos]]` (`(kind, id, pos)`, kind `"guard"`/`"camera"`), `visible_to_observers() -> frozenset[Pos]` (union, last perceive)
  - Ghost mode: the player is never detected and never captured (solver only).

- [ ] **Step 1: Write failing tests** (small hand-made maps; each test name says the rule):
  - `test_illegal_move_does_not_advance_turn` (wall and guard tile: `step` returns `False`, `turn` unchanged)
  - `test_exit_without_treasure_does_not_win`, `test_exit_with_treasure_wins`
  - `test_guard_sighting_starts_chase_without_alarm` (`alarm_active` stays `False`)
  - `test_chasing_guard_runs_two_tiles`
  - `test_running_guard_cannot_jump_over_player` (guard 2 tiles away in a line, chasing → `LOST`)
  - `test_adjacent_guard_is_not_capture`
  - `test_lost_player_starts_belief_at_last_seen` (belief `{last_seen}` right after losing sight; grows next turn)
  - `test_search_gives_up_after_15_turns_and_returns_to_route` (`RETURN`, then `PATROL` at its resume tile)
  - `test_hidden_player_is_invisible_and_tile_leaves_belief`
  - `test_player_seen_entering_hide_gets_caught`
  - `test_camera_alarm_calls_two_nearest_and_they_run` (responders move 2 tiles/turn; a far guard keeps patrolling)
  - `test_camera_tracks_within_limits_then_loses`
  - `test_alarm_ends_when_responders_return`
  - `test_guards_share_tile_in_corridor` (two guards on crossing routes in a 1-wide corridor: positions keep changing for 20 turns, no exception)
  - `test_search_with_unreachable_belief_gives_up`
  - `test_sensing_lists_unseen_nearby_observers`
  - `test_ghost_mode_never_detects`
  - `test_core_is_pygame_free` (subprocess: import every `last_seen.core` module, assert `"pygame" not in sys.modules`)
- [ ] **Step 2: Run** → FAIL. **Implement** `game.py` following sections 3.3–3.12 exactly (keep `step` short: one private method per turn phase: `_move_player`, `_perceive`, `_resolve_hiding`, `_guard_phase`, `_move_guard`, `_decide`, `_camera_phase`, `_end_turn`). **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add game state with full turn order`.

### Task 9: Solver

**Files:** Create `src/last_seen/core/solver.py`, `src/last_seen/tools/__init__.py`, `src/last_seen/tools/solve.py`; Test `tests/core/test_solver.py`

**Interfaces:**
- Consumes: `GameState` (ghost mode), `Action`, `astar` (Tasks 4, 8).
- Produces:
  - `@dataclass(frozen=True) Timeline(visible: list[frozenset[Pos]], guard_steps: list[frozenset[Pos]], guard_end: list[frozenset[Pos]])`
  - `build_timeline(level: Level, cfg: Config, turns: int) -> Timeline`
  - `@dataclass(frozen=True) Solution(actions: tuple[Action, ...], waits: int)` with property `turns -> int`
  - `solve(level: Level, cfg: Config = DEFAULT, max_turns: int | None = None) -> Solution | None` (default horizon `cfg.SOLVER_MAX_TURNS`)
  - `naive_route_is_safe(level: Level, cfg: Config = DEFAULT) -> bool`
  - CLI `uv run python -m last_seen.tools.solve [map]` prints turns, waits and the action string (`U R D L .`)

- [ ] **Step 1: Write failing tests:** `test_needs_waiting_map` (a corridor with a patrolling guard: `solve` finds a solution with `waits >= 1`; `naive_route_is_safe` is `False`); `test_unsolvable_returns_none` (a camera permanently covering the only door); `test_solution_wins_in_real_game` (replay `solution.actions` in a fresh `GameState` → `WON`, never detected).
- [ ] **Step 2: Run** → FAIL. **Implement** per section 5.3 (BFS by turn layers; per layer a set of `(pos, has_treasure, hidden)`; parent links to rebuild actions). **Run** → PASS.
- [ ] **Step 3: Commit** `feat(core): add stealth solver that proves map solvability`.

### Task 10: The main map

**Files:** Create `assets/maps/main.txt`; Test `tests/core/test_main_map.py`

**Interfaces:**
- Consumes: `load_level`, `solve`, `naive_route_is_safe`, `GameState`.
- Produces: `assets/maps/main.txt` meeting section 5.2; helper `MAIN_MAP: Path` in `last_seen.config`.

- [ ] **Step 1: Write failing tests:** `test_main_map_shape_and_counts` (40×25; 4–5 guards; 3–4 cameras; ≥ 6 `H`); `test_main_map_all_floor_reachable`; `test_main_map_is_solvable` (`solve(...)` not `None`); `test_main_map_needs_timing` (`naive_route_is_safe` is `False`); `test_main_map_solution_wins_in_real_game`; `test_turn_is_fast` (mean `step` time over 100 waits < 50 ms).
- [ ] **Step 2: Design the map** (section 5.2). Iterate with `uv run python -m last_seen.tools.solve` until all tests pass and the solution is 1.5–3× the shortest route. In the commit message, state the solution length and the shortest route length.
- [ ] **Step 3: Run** → PASS. **Commit** `feat(map): add the main 40x25 heist map`.

### Task 11: Sprites and asset loading

**Files:** Create `assets/sprites/*`, `assets/sprites/LICENSE-kenney.txt`, `src/last_seen/ui/__init__.py`, `src/last_seen/ui/assets.py`, `tests/ui/conftest.py`; Test `tests/ui/test_assets.py`

**Interfaces:**
- Produces: `class SpriteBank`: `load(folder: Path, tile_size: int) -> SpriteBank` (classmethod; scales to the tile size; missing files are allowed), `get(name: str, facing: str | None = None) -> pygame.Surface | None` (rotated copies cached). Names: `floor`, `wall`, `player`, `guard`, `hide`, `exit`, `treasure`, `camera`.

- [ ] **Step 1:** Get the Kenney "Top-down Shooter" pack (section 8). Copy only the chosen PNGs into `assets/sprites/` with fixed names, plus the license.
- [ ] **Step 2: Write failing tests** (headless): `test_loads_known_sprites`; `test_missing_folder_returns_none_not_crash`; `test_rotation_cached`.
- [ ] **Step 3: Run** → FAIL. **Implement**. **Run** → PASS. **Commit** `feat(ui): add sprite bank with shape fallback`.

### Task 12: Game window, menu and board

**Files:** Create `src/last_seen/ui/app.py`, `board.py`, `scenes/__init__.py`, `scenes/menu.py`, `scenes/game_scene.py`; Modify `__main__.py`; Test `tests/ui/test_smoke.py`

**Interfaces:**
- Consumes: `GameState`, `Action`, `load_level`, `SpriteBank`, `Config`.
- Produces: `class App` (`run() -> None`; scene stack; window `(40 + panel) × 25` tiles); `class Scene` protocol (`handle(event) -> None`, `update(dt: float) -> None`, `draw(surface) -> None`); `draw_board(surface, state: GameState, sprites: SpriteBank, *, debug: bool) -> None` (static layer cached; fog; sensing glows; actors; win/lose message); `KEYMAP: dict[int, Action]`.

- [ ] **Step 1: Write failing tests** (headless): `test_app_runs_frames` (start the game scene, feed 10 key events, render 30 frames, no exception); `test_illegal_key_does_not_advance_turn` (walk into a wall: `state.turn` unchanged); `test_restart_key_resets_state`; `test_board_renders_non_blank`.
- [ ] **Step 2: Run** → FAIL. **Implement** (menu with the four entries of 3.18; game scene controls of 3.18; fog per 3.13; sensing per 3.11; cameras drawn on their wall edge). **Run** → PASS. Tell Baran he can open the window with `uv run last-seen` to look at it; do not wait for his answer.
- [ ] **Step 3: Commit** `feat(ui): add menu, game scene and board drawing`.

### Task 13: Debug overlays and info panel

**Files:** Create `src/last_seen/ui/overlays.py`, `src/last_seen/ui/panel.py`; Modify `scenes/game_scene.py`; Test `tests/ui/test_overlays.py`

**Interfaces:**
- Produces: `order_color(index: int, total: int) -> tuple[int, int, int]` (light → dark); `draw_debug(surface, state: GameState) -> None`; `draw_panel(surface, rect, state: GameState, *, debug: bool, elapsed_s: float) -> None`; `panel_lines(state, *, debug: bool) -> list[str]` (pure text, testable).

- [ ] **Step 1: Write failing tests:** `test_order_color_gets_darker` (sum of RGB strictly decreases from index 0 to `total-1`); `test_panel_hides_guard_rows_without_debug`; `test_panel_shows_guard_rows_in_debug` (a row contains the guard id, its state and `"nodes"`); `test_panel_shows_belief_counts`; `test_debug_draw_runs`.
- [ ] **Step 2: Run** → FAIL. **Implement** per 3.14 and 3.15 (simple and readable; legend explains every colour). **Run** → PASS.
- [ ] **Step 3: Commit** `feat(ui): add debug overlays and info panel`.

### Task 14: Algorithm Lab

**Files:** Create `src/last_seen/core/lab.py`, `src/last_seen/ui/scenes/lab_scene.py`; Test `tests/core/test_lab.py`, extend `tests/ui/test_smoke.py`

**Interfaces:**
- Consumes: `STEPPERS`, `run`, `SearchEvent`, `BeliefState`, `visible_tiles`.
- Produces: `class LabSession(grid: Grid, cfg: Config = DEFAULT)` with `algorithm`, `start`, `goal`, `explored: list[Pos]`, `frontier: set[Pos]`, `current: SearchEvent | None`, `result: SearchResult | None`, `steps: int`; `set_start(p)`, `set_goal(p)`, `set_algorithm(name)` (each resets the run); `step() -> bool`; `run_all() -> None` (on finish re-runs `run()` for an honest `time_ms`); belief mode: `belief: BeliefState | None`, `observer: Pos | None`, `observer_facing: str`, `belief_reset(p)`, `place_observer(p)`, `rotate_observer()`, `belief_predict()`, `belief_update() -> int`.

- [ ] **Step 1: Write failing tests:** `test_stepping_to_end_equals_run` (for all three algorithms: `explored` == `run(...)`.expanded and paths equal); `test_changing_algorithm_resets`; `test_frontier_never_contains_explored`; `test_belief_predict_then_update_with_observer`; Lab smoke test in `test_smoke.py`.
- [ ] **Step 2: Run** → FAIL. **Implement** `LabSession`, then the scene per 3.17. **Run** → PASS.
- [ ] **Step 3: Commit** `feat: add algorithm lab with step-by-step search and belief demo`.

### Task 15: Experiments, charts and screenshots

**Files:** Create `src/last_seen/experiments/__init__.py`, `compare.py`, `src/last_seen/ui/screenshots.py`, outputs in `docs/figures/`; Test `tests/core/test_compare.py`

**Interfaces:**
- Produces: `sample_pairs(grid, n: int, seed: int) -> list[tuple[Pos, Pos]]`; `run_comparison(level, pairs) -> list[dict]`; `write_outputs(rows, out_dir: Path) -> None` (CSV, 4 PNGs, `summary.md`); `main(argv: list[str] | None = None) -> None`; `screenshots.main() -> None`.

- [ ] **Step 1: Write failing tests:** `test_pairs_are_reachable_and_deterministic`; `test_astar_and_bfs_costs_equal_in_results`; `test_greedy_cost_never_below_optimal`; `test_outputs_written` (tmp dir: CSV columns of section 6, 4 PNGs, `summary.md`).
- [ ] **Step 2: Run** → FAIL. **Implement**. **Run** → PASS.
- [ ] **Step 3: Generate** the real outputs on the main map (`--pairs 300 --seed 465`) and the screenshots; look at every image and fix anything unreadable. Commit the outputs.
- [ ] **Step 4: Commit** `feat: add algorithm comparison charts and screenshots`.

### Task 16: README, packaging and GitHub

**Files:** Modify `README.md`; Create `scripts/make_submission.sh`; Test `tests/test_submission.py`

**Interfaces:**
- Produces: `scripts/make_submission.sh` (runs tests, then `git archive --format=zip --prefix=LastSeen/ -o dist/LastSeen_SENG465_source.zip HEAD`).

- [ ] **Step 1: Write failing test** `test_zip_contents` (run `git archive` of `HEAD` to a tmp path: contains `LastSeen/src/last_seen/core/game.py`, `LastSeen/assets/maps/main.txt`, `LastSeen/README.md`; contains nothing under `.venv/`, `dist/`, `docs/lectures/`, `assets/vendor/`, `__pycache__/`). The study guide is checked in Task 18.
- [ ] **Step 2: Implement** the script; write the full README (section 10). **Run** → PASS.
- [ ] **Step 3: Ask Baran**, then create the private repo: `gh repo create last-seen --private --source=. --remote=origin --push`. Tell him in Turkish how to add Senanur and Berkay (repo → Settings → Collaborators → Add people).
- [ ] **Step 4: Commit** `docs: write README and add submission script`, push.

### Task 17: Study guide (Turkish)

**Files:** Create `docs/STUDY_GUIDE.md`

- [ ] **Step 1: Read** the lecture PDFs in `docs/lectures/` (if present) to cite exact slide numbers.
- [ ] **Step 2: Write** the guide in Turkish, plain and short sentences, code terms in English, short code excerpts from the real files. Sections:
  1. Projeyi 5 dakikada anlamak (ne, neden, nasıl oynanır)
  2. Çalıştırma ve sınav demo senaryosu (tuş tuş: debug aç, bir görevliye görün, kaç, saklan, belief göster, kamera alarmı, Lab'de A* ve Greedy farkı)
  3. Klasör yapısı ve iki katman (neden `core` Pygame kullanmıyor)
  4. Bir turun yolculuğu: `GameState.step()` adım adım
  5. Dosya dosya anlatım: her dosyanın amacı, önemli sınıf ve fonksiyonları, kritik satırların açıklaması, "hoca burada ne sorabilir"
  6. Algoritmalar: A*, Greedy, BFS ve belief state; slayt referansı, slayttaki pseudo-code ile bizim kodun eşleşmesi, zaman/bellek karmaşıklığı, admissible ve consistent, neden BFS hedef seçiyor A* yürüyor, Greedy'nin neden optimal olmadığına haritadan gerçek bir örnek
  7. Görüş, görüş hattı ve koni (arama algoritması değil), sezgi, gri örtü
  8. Kameralar ve alarm (en yakın 2 görevli için tek BFS)
  9. Saklanma ve belief hilesi (değişmez kural ve bilerek yapılan istisna)
  10. Harita ve çözücü: haritanın çözülebilir olduğunu nasıl kanıtlıyoruz
  11. Deney sonuçları: `summary.md`'deki gerçek sayılar ve grafiklerin yorumu
  12. Ortam türü (IntelligentAgents.pdf, slayt 15): oyunumuz observable mı, deterministic mi, episodic mi, static mi, discrete mi, multi-agent mı; ajan türü
  13. Neden minimax / alpha-beta kullanmadık (AdversarialSearchGames.pdf)
  14. Testler: neyi kanıtlıyorlar, nasıl çalıştırılır
  15. Config: hangi sayı neyi değiştirir
  16. Olası sınav soruları: en az 40 Türkçe soru ve kısa cevap (konulara göre gruplu)
  17. English Q&A: at least 20 questions with short answers
  18. Bilinen sınırlamalar ve "neden böyle yaptık" kararları
  19. Sözlük: terimlerin Türkçe ve İngilizce karşılıkları
- [ ] **Step 3: Check** every number, file name and function name in the guide against the code and `docs/figures/summary.md`.
- [ ] **Step 4: Commit** `docs: add Turkish study guide`, push.

### Task 18: Final verification

- [ ] **Step 1:** Fresh clone into a temp folder; `uv sync`; `uv run pytest -q` (all pass); `uv run ruff check .`.
- [ ] **Step 2:** `uv run python -m last_seen.tools.solve` → prints a solution. Give Baran a short Turkish checklist to try by hand: win once (the solver's action string helps), debug mode, the panel, `G`, the Lab (all three algorithms and belief mode), restart and menu. Fix whatever he reports.
- [ ] **Step 3:** `scripts/make_submission.sh` → zip exists; list its contents and check them (it must include `docs/STUDY_GUIDE.md` and `docs/figures/`).
- [ ] **Step 4:** Update `docs/progress.md`; tag `v1.0.0`; push with tags.
- [ ] **Step 5:** Tell Baran in Turkish: what is done, where the zip is, how to run the game, that the study guide is ready to send to the team, and that the poster is the next step (the instructor's pptx template is needed).
