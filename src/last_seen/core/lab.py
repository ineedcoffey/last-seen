"""Algorithm Lab logic: run a search one expansion at a time, and a belief-state sandbox.

The Lab runs the same step generators (STEPPERS) the game uses, so what is shown on
screen is the real code (build guide, section 3.17). No pygame here: the scene only
draws this session's state.
"""

from __future__ import annotations

from last_seen.config import DEFAULT, Config
from last_seen.core.belief import BeliefState
from last_seen.core.geometry import FACING_DEG
from last_seen.core.grid import Grid, Pos, player_neighbors
from last_seen.core.search import STEPPERS, SearchEvent, SearchGen, SearchResult, run
from last_seen.core.vision import visible_tiles

_FACINGS = ("N", "E", "S", "W")


class LabSession:
    """One search run that can be advanced step by step, plus a belief demo."""

    def __init__(self, grid: Grid, cfg: Config = DEFAULT) -> None:
        self.grid = grid
        self.cfg = cfg
        self.algorithm = "astar"
        self.start: Pos | None = None
        self.goal: Pos | None = None
        # belief mode
        self.belief: BeliefState | None = None
        self.observer: Pos | None = None
        self.observer_facing = "E"
        self.reset()

    # ----------------------------------------------------------------- search mode

    def reset(self) -> None:
        """Forget the current run (start, goal and algorithm stay)."""
        self.explored: list[Pos] = []
        self.frontier: set[Pos] = {self.start} if self.start is not None else set()
        self.current: SearchEvent | None = None
        self.result: SearchResult | None = None
        self.steps = 0
        self._gen: SearchGen | None = None

    def set_start(self, p: Pos) -> None:
        """Choose the start tile (walls are ignored) and reset the run."""
        if self.grid.walkable(p):
            self.start = p
            self.reset()

    def set_goal(self, p: Pos) -> None:
        """Choose the goal tile (walls are ignored) and reset the run."""
        if self.grid.walkable(p):
            self.goal = p
            self.reset()

    def set_algorithm(self, name: str) -> None:
        """Choose "astar", "greedy" or "bfs" and reset the run."""
        if name not in STEPPERS:
            raise ValueError(f"unknown algorithm {name!r}")
        self.algorithm = name
        self.reset()

    def step(self) -> bool:
        """Advance one expansion. Returns True if anything changed (False when done)."""
        if self.start is None or self.goal is None or self.result is not None:
            return False
        if self._gen is None:
            self._gen = self._new_generator()
        try:
            event = next(self._gen)
        except StopIteration:
            self._finish()
            return True
        self.explored.append(event.expanded)
        self.frontier.discard(event.expanded)
        self.frontier.update(event.added)
        self.current = event
        self.steps += 1
        return True

    def run_all(self) -> None:
        """Step until the search ends."""
        while self.step():
            pass

    def _new_generator(self) -> SearchGen:
        assert self.start is not None and self.goal is not None
        return STEPPERS[self.algorithm](player_neighbors(self.grid), self.start, self.goal)

    def _finish(self) -> None:
        """The generator returned. Re-run it in one go for an honest time_ms: stepping
        includes the UI's pauses, which would make the time meaningless."""
        self.result = run(self._new_generator())
        if self.result.path is not None:
            self.frontier.discard(self.result.path[-1])

    # ----------------------------------------------------------------- belief mode

    def belief_reset(self, p: Pos) -> None:
        """Last-seen tile: b = {p}."""
        if self.grid.walkable(p):
            self.belief = BeliefState(p)

    def place_observer(self, p: Pos) -> None:
        """Put the observer (a guard) on a tile."""
        if self.grid.walkable(p):
            self.observer = p

    def rotate_observer(self) -> None:
        """Turn the observer clockwise: N -> E -> S -> W."""
        i = _FACINGS.index(self.observer_facing)
        self.observer_facing = _FACINGS[(i + 1) % 4]

    def observer_view(self) -> frozenset[Pos]:
        """What the observer sees with a guard's cone."""
        if self.observer is None:
            return frozenset()
        return visible_tiles(
            self.grid,
            self.observer,
            FACING_DEG[self.observer_facing],
            self.cfg.GUARD_FOV_DEG,
            self.cfg.GUARD_RANGE,
        )

    def belief_predict(self) -> None:
        """PREDICT: the player may have moved one tile. Starts a new 'turn' of markers."""
        if self.belief is not None:
            self.belief.begin_turn()
            self.belief.predict(self.grid)

    def belief_update(self) -> int:
        """UPDATE with what the observer sees; returns how many tiles were removed."""
        if self.belief is None:
            return 0
        before = len(self.belief)
        self.belief.update(self.observer_view())
        return before - len(self.belief)
