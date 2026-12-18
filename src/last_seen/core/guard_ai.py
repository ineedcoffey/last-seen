"""Helpers for guard decisions: search targets, path planning, patrol (section 3.6, 3.9)."""

from __future__ import annotations

from last_seen.core.actors import Guard
from last_seen.core.belief import BeliefState
from last_seen.core.grid import NeighborFn, Pos
from last_seen.core.search import SEARCHES, SearchResult, bfs


def choose_search_target(
    guard: Guard, belief: BeliefState, reserved: set[Pos], neighbors: NeighborFn
) -> tuple[Pos | None, SearchResult]:
    """Pick the nearest belief tile by walking distance, preferring one no other guard took.

    BFS is used because the goal is a *condition* ("a tile in the belief"), not one known
    tile; the first tile BFS generates that satisfies it is the nearest one. Guard
    neighbours never include hiding tiles, so guards never search inside them.
    """
    result = bfs(neighbors, guard.pos, lambda p: p in belief and p not in reserved)
    if not result.found and reserved:
        result = bfs(neighbors, guard.pos, lambda p: p in belief)  # share a target
    target = result.path[-1] if result.path else None
    return target, result


def plan_path(algorithm: str, neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchResult:
    """Run the named search ("astar", "greedy" or "bfs") from start to goal."""
    return SEARCHES[algorithm](neighbors, start, goal)


def next_patrol_tile(guard: Guard) -> Pos:
    """The next tile of the guard's patrol loop (wraps around)."""
    return guard.loop[(guard.loop_index + 1) % len(guard.loop)]
