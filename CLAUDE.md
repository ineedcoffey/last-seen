# Last Seen — notes for Claude

Read `docs/build-guide.md` (design + plan) and `docs/progress.md` (what is done) first.
Continue from the first unfinished task.

## Rules (build guide, Part 0)
- Talk to Baran in Turkish, short plain sentences; explain unfamiliar terms in one line.
- Code, comments, commit messages, README and in-game text: English. `docs/STUDY_GUIDE.md`: Turkish.
- Ask before: installing system software, `sudo`, creating the GitHub repo, deleting files you did not create.
- After every task: tests + ruff pass, one line in `docs/progress.md`, Conventional Commit on `main`.
- Never open the project's old GitHub repo. `docs/lectures/` is git-ignored.

## Global constraints
- `core` never imports `pygame` (a test enforces it).
- No pathfinding or graph libraries; every algorithm is hand-written.
- Neighbour order N, E, S, W; angles 0 = E, 90 = S, 180 = W, 270 = N.
- Gameplay is deterministic; experiments use seed 465.
- Config values exactly as in build guide section 3.19.

## Commands
- Tests: `uv run pytest -q`
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Game: `uv run last-seen`
- Solver: `uv run python -m last_seen.tools.solve`
- Experiments: `uv run python -m last_seen.experiments.compare`
