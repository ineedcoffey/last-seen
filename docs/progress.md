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
- Task 8: complete — `GameState` with the exact 13-phase turn order, perceive, hiding, alarm, guard states, sensing, ghost mode; core proven pygame-free.
- Task 9: complete — timeline from a ghost GameState, BFS solver over (turn, pos, treasure, hidden), naive-route check, `tools.solve` CLI; replay of the solution wins in the real engine.
- Task 10: complete — main 40x25 map (7 offices + vault with 2 doors, 5 guards, 4 cameras, 8 hiding spots); solver: 118 turns (2 waits) vs shortest route 50 (ratio 2.36); naive route unsafe.
- Task 11: code complete — `SpriteBank` (scaled, rotated copies cached, missing sprite → None → shapes). Sprite files not added (see Final).
- Task 12: complete — `App` (scene stack, `frame()` for headless tests), menu, game scene, board drawing with fog, cones, sensing glows, wall-edge cameras, win/lose box.
- Task 13: complete — debug overlays (expansion order gradient, belief with added/removed marks, guard paths and targets), info panel with event log, guard table, belief counts and legend.
- Task 14: complete — `LabSession` (same step generators as the game, frontier/explored/current, honest `time_ms` on finish, belief sandbox) and the Lab scene (search + belief modes, panel with g/h/f, legend).
- Task 15: complete — experiment (300 pairs, seed 465): A* 44.9 nodes, Greedy 39.2 (39% suboptimal, +8.9%), BFS 294.5; 4 charts, results.csv, summary.md; 7 screenshots in docs/figures/screens/.
- Task 16: README and `scripts/make_submission.sh` done; zip contents tested. GitHub repo created and pushed on 18 December: https://github.com/ineedcoffey/last-seen.
- Task 17: complete — docs/STUDY_GUIDE.md (Turkish, 19 sections, 48 TR + 24 EN Q&A, slide numbers from the lecture PDFs, real experiment numbers, tested demo key sequences).
- Task 18: complete — fresh clone: uv sync, 162 tests, ruff clean; solver 118 turns; dist/LastSeen_SENG465_source.zip (107 files, includes STUDY_GUIDE and figures). Tagged v1.0.0. The items still open then were closed afterwards (see Final).
- Extra: fullscreen — scaled window (pygame.SCALED | RESIZABLE), F11 or Cmd/Ctrl+F toggles fullscreen; drawing size and mouse mapping unchanged.

## Final (22 December)
- Poster: `docs/poster/LastSeen_SENG465_Poster.pdf` (+ editable `.pptx`), made from the instructor's A0 template with the real numbers, charts and screenshots of `docs/figures/`.
- Sprites: not added. The game keeps its shape drawing, so the poster screenshots match the game exactly and no untested change goes in a week before the exam.
- README: poster and study guide links, what is submitted, art note.
- Check on 22 December: 164 tests pass (2 came with the fullscreen change), ruff clean; study guide test count updated.
- Tagged `v1.1.0` (final submission); the source zip was rebuilt from that commit.
- Left for the team: play the game once from start to win before the exam.

## Decisions
- Python 3.15: newest version with pygame-ce 2.5.8 macOS wheels (universal2, includes arm64) and matplotlib arm64 wheels.
- uv installed with Homebrew (approved by Baran).
- Ruff rules: E, F, W, I, B, UP, SIM (line length 100).
- `.superpowers/` added to `.gitignore` (agent scratch folder).
- ruff excludes `docs/` (newer ruff formats Python blocks inside Markdown; the build guide must stay unchanged).
- Alarm "ties by guard id" = guards at the same walking distance are ordered by id (the BFS reaches tiles at the same depth in N/E/S/W order, not id order).
- Belief start: if the player moved after the last sighting (lost in perceive step 6), the new belief `{last_seen}` gets one PREDICT right away. Without it the step-6 UPDATE would remove `last_seen` and the belief would be empty even though the player is just one tile away (this keeps the invariant of section 3.9).
- Alarm responders that are still in PATROL when the camera loses the player go straight to SEARCH ("go to the last-seen position and search", section 3.8); the belief also starts at that moment.
- End of turn: belief and last-seen are dropped only if no guard is in CHASE/SEARCH, none is responding, and the player is not seen right now (otherwise a camera sighting at step 10 would be forgotten before responders act).
- A searching guard whose team-mate sees the player heads for that position (the belief is `None` while someone sees the player).
- Event "gN spotted the player" is written when the guard starts chasing (so it is never lost between turns).
- `MAIN_MAP`, `ROOT` and `SPRITES_DIR` paths were added to `config.py` in Task 9 (the solver CLI needs the default map path).
- Solver: reaching the exit with the treasure counts as a win before the visibility check, exactly like turn phase 4 of the engine.
- Main map: corridors are 2 tiles wide. A camera's eye tile is always visible, so a camera in a 1-wide corridor would close that corridor for good; 2-wide corridors keep a lane past every camera.
- "No hiding spot on a guard route" is tested as: no H tile lies on any guard's patrol loop.
- Kenney's site answers automated downloads with 403 Forbidden. Task 11 code (`SpriteBank` + shape fallback) is done; the sprite files will be added once Baran downloads the pack into `assets/vendor/`. The UI is built against the shape fallback meanwhile. Final decision: the shapes stay (see Final).
- `ui/text.py` added (font cache + `draw_text`), shared by all scenes; not in the file list of section 7 but keeps drawing code small.
- Screenshots are real game positions: a small beam search over player actions finds a chase, a belief search and a camera alarm; play/win frames replay the solver's solution. Nothing is staged by editing the state.
- Debug overlays are drawn under the actors (`draw_board(..., under_actors=...)`), so the player and guards stay visible in debug mode.
- Chart palette (A* blue `#257de0`, Greedy orange `#f47230`, BFS aqua `#00b894`) passed the colour-blind validator; bars carry value labels because two colours are below 3:1 contrast on white.
