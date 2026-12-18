"""Hand-written search algorithms with one shared interface (build guide, section 4)."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from last_seen.core.grid import NeighborFn, Pos
from last_seen.core.search.astar import astar, astar_steps
from last_seen.core.search.base import SearchEvent, SearchGen, SearchResult, run
from last_seen.core.search.bfs import bfs, bfs_steps
from last_seen.core.search.greedy import greedy, greedy_steps

STEPPERS: dict[str, Callable[..., SearchGen]] = {
    "astar": astar_steps,
    "greedy": greedy_steps,
    "bfs": bfs_steps,
}
SEARCHES: dict[str, Callable[..., SearchResult]] = {"astar": astar, "greedy": greedy, "bfs": bfs}
DISPLAY_NAMES: dict[str, str] = {"astar": "A*", "greedy": "Greedy Best-First", "bfs": "BFS"}


def route_loop(neighbors: NeighborFn, waypoints: Sequence[Pos]) -> tuple[Pos, ...]:
    """A guard's patrol loop: A* paths between consecutive waypoints and back to the first.

    The loop does not repeat the first tile at the end; after the last tile the guard steps
    to loop[0] again. Raises ValueError if a leg has no path.
    """
    if len(waypoints) == 1:
        return (waypoints[0],)
    loop: list[Pos] = []
    for i, a in enumerate(waypoints):
        b = waypoints[(i + 1) % len(waypoints)]
        leg = astar(neighbors, a, b)
        if leg.path is None:
            raise ValueError(f"no path from waypoint {a} to {b}")
        loop.extend(leg.path[:-1])
    return tuple(loop)


__all__ = [
    "DISPLAY_NAMES",
    "SEARCHES",
    "STEPPERS",
    "SearchEvent",
    "SearchGen",
    "SearchResult",
    "astar",
    "astar_steps",
    "bfs",
    "bfs_steps",
    "greedy",
    "greedy_steps",
    "route_loop",
    "run",
]
