"""A* search (Searching.pdf, "Informed Search": A*, f = g + h).

h = Manhattan distance (h2 of the 8-puzzle example). On a 4-connected grid where every
step costs 1, Manhattan never overestimates (admissible) and drops by at most 1 per step
(consistent), so A* with the goal test on expansion returns a shortest path.
"""

from __future__ import annotations

import heapq
from itertools import count

from last_seen.core.grid import NeighborFn, Pos, manhattan
from last_seen.core.search.base import (
    SearchEvent,
    SearchGen,
    SearchResult,
    found,
    not_found,
    run,
    trivial,
)


def astar_steps(neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchGen:
    """A* graph search as a step generator: one SearchEvent per expanded node.

    Priority (f, h, insertion counter): ties on f prefer the node nearer the goal, then the
    older entry, so the result is deterministic.
    """
    if start == goal:
        return trivial("astar", start)
    tie = count()
    h0 = manhattan(start, goal)
    frontier: list[tuple[int, int, int, Pos]] = [(h0, h0, next(tie), start)]
    g: dict[Pos, int] = {start: 0}
    parent: dict[Pos, Pos | None] = {start: None}
    closed: set[Pos] = set()
    expanded: list[Pos] = []
    while frontier:
        _, h, _, node = heapq.heappop(frontier)
        if node in closed:
            continue  # stale entry: this node was already expanded via a cheaper path
        closed.add(node)
        expanded.append(node)
        if node == goal:  # goal test on expansion keeps A* optimal
            yield SearchEvent(node, (), g[node], h)
            return found("astar", parent, goal, expanded)
        added: list[Pos] = []
        for nb in neighbors(node):
            new_g = g[node] + 1
            if nb in closed or new_g >= g.get(nb, new_g + 1):
                continue
            g[nb] = new_g
            parent[nb] = node
            nh = manhattan(nb, goal)
            heapq.heappush(frontier, (new_g + nh, nh, next(tie), nb))
            added.append(nb)
        yield SearchEvent(node, tuple(added), g[node], h)
    return not_found("astar", expanded)


def astar(neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchResult:
    """Run A* to the end and return the timed result."""
    return run(astar_steps(neighbors, start, goal))
