"""Belief state: the set of tiles where the player might be (team knowledge).

Source: SearchInComplexEnvs.pdf, slides 43 and 56-60 (belief states, PREDICT and UPDATE in
partially observable environments). Adaptation: in the slides the agent does not know its
*own* state; here the guards do not know the *player's* position. Same loop:
predict (the player may have moved), observe, update (remove tiles seen empty).
"""

from __future__ import annotations

from collections.abc import Iterable

from last_seen.core.grid import Grid, Pos


class BeliefState:
    """A set of possible player tiles, plus what changed this turn (for debug drawing)."""

    def __init__(self, start: Pos) -> None:
        self._tiles: set[Pos] = {start}
        self._added: set[Pos] = set()
        self._removed: set[Pos] = set()

    @property
    def tiles(self) -> frozenset[Pos]:
        """The current belief b."""
        return frozenset(self._tiles)

    @property
    def last_added(self) -> frozenset[Pos]:
        """Tiles added by the last PREDICT."""
        return frozenset(self._added)

    @property
    def last_removed(self) -> frozenset[Pos]:
        """Tiles removed by the UPDATEs of the current turn."""
        return frozenset(self._removed)

    def begin_turn(self) -> None:
        """Clear this turn's added/removed markers."""
        self._added.clear()
        self._removed.clear()

    def predict(self, grid: Grid) -> None:
        """PREDICT: the player moved at most one tile, so add every walkable neighbour.

        Hiding tiles are included (the player can walk onto them); walls are not.
        """
        new = {q for p in self._tiles for q in grid.neighbors(p, allow_hide=True)}
        self._added = new - self._tiles
        self._tiles |= new

    def update(self, seen_empty: Iterable[Pos]) -> None:
        """UPDATE: remove every tile an observer saw without seeing the player there."""
        removed = self._tiles.intersection(seen_empty)
        self._tiles -= removed
        self._removed |= removed

    def reset(self, p: Pos) -> None:
        """Start again from a single known tile: b = {p}."""
        self._tiles = {p}
        self.begin_turn()

    def is_empty(self) -> bool:
        """True when every possible tile has been ruled out."""
        return not self._tiles

    def __len__(self) -> int:
        return len(self._tiles)

    def __contains__(self, p: object) -> bool:
        return p in self._tiles
