"""The tile grid: tile types, coordinates and neighbour functions.

Coordinates are (x, y): x = column, y = row, y grows downward.
Movement is 4-directional and every step costs 1.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from enum import Enum

Pos = tuple[int, int]
NeighborFn = Callable[[Pos], Iterable[Pos]]


class Tile(Enum):
    """One character of the map file."""

    WALL = "#"
    FLOOR = "."
    START = "P"
    TREASURE = "$"
    EXIT = "E"
    HIDE = "H"


# Insertion order is N, E, S, W. Every search expands neighbours in this order,
# which makes every result deterministic.
DIRS: dict[str, Pos] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}


class Grid:
    """A rectangular, immutable grid of tiles."""

    def __init__(self, rows: Sequence[str]) -> None:
        self._rows: tuple[tuple[Tile, ...], ...] = tuple(
            tuple(Tile(ch) for ch in row) for row in rows
        )
        self.height: int = len(self._rows)
        self.width: int = len(self._rows[0]) if self._rows else 0

    def in_bounds(self, p: Pos) -> bool:
        """True if p lies inside the grid."""
        x, y = p
        return 0 <= x < self.width and 0 <= y < self.height

    def tile(self, p: Pos) -> Tile:
        """The tile at p (p must be in bounds)."""
        x, y = p
        return self._rows[y][x]

    def is_wall(self, p: Pos) -> bool:
        """True for wall tiles. Outside the grid counts as wall, so callers need no bounds check."""
        return not self.in_bounds(p) or self.tile(p) is Tile.WALL

    def walkable(self, p: Pos) -> bool:
        """True for every non-wall tile inside the grid (hiding spots included)."""
        return not self.is_wall(p)

    def neighbors(
        self, p: Pos, *, allow_hide: bool = True, extra: frozenset[Pos] = frozenset()
    ) -> list[Pos]:
        """Walkable 4-neighbours of p in N, E, S, W order.

        Hiding tiles are included only if allow_hide is True or the tile is in extra.
        """
        x, y = p
        result: list[Pos] = []
        for dx, dy in DIRS.values():
            q = (x + dx, y + dy)
            if not self.walkable(q):
                continue
            if self.tile(q) is Tile.HIDE and not allow_hide and q not in extra:
                continue
            result.append(q)
        return result

    def positions(self, tile: Tile) -> list[Pos]:
        """All positions holding the given tile type, row by row."""
        return [(x, y) for y, row in enumerate(self._rows) for x, t in enumerate(row) if t is tile]

    def walkable_positions(self) -> list[Pos]:
        """All non-wall positions, row by row."""
        return [
            (x, y)
            for y, row in enumerate(self._rows)
            for x, t in enumerate(row)
            if t is not Tile.WALL
        ]


def player_neighbors(grid: Grid) -> NeighborFn:
    """Neighbour function for the player: may walk onto hiding spots."""
    return lambda p: grid.neighbors(p, allow_hide=True)


def guard_neighbors(grid: Grid, allowed_hide: frozenset[Pos] = frozenset()) -> NeighborFn:
    """Neighbour function for guards: never through hiding spots, except those in allowed_hide.

    allowed_hide holds the hiding tile of an exposed player, so guards can come and catch them.
    """
    return lambda p: grid.neighbors(p, allow_hide=False, extra=allowed_hide)


def manhattan(a: Pos, b: Pos) -> int:
    """|dx| + |dy|: the A* / Greedy heuristic (h2 of the 8-puzzle example in Searching.pdf)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def euclid(a: Pos, b: Pos) -> float:
    """Straight-line distance between tile centres; used for vision range."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def direction_name(a: Pos, b: Pos) -> str:
    """Name (N/E/S/W) of the step from a to an adjacent tile b."""
    delta = (b[0] - a[0], b[1] - a[1])
    for name, d in DIRS.items():
        if d == delta:
            return name
    raise ValueError(f"{a} and {b} are not adjacent")
