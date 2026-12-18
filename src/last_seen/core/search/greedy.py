"""Greedy Best-First Search (Searching.pdf, "Greedy search": f = h).

It always expands the node that *looks* closest to the goal and ignores the cost so far,
so it usually expands fewer nodes than A* but is not optimal.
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


def greedy_steps(neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchGen:
    """Greedy best-first graph search as a step generator.

    Priority (h, insertion counter). A node is added to the frontier only the first time it
    is reached (closed set + reached set), so the search always terminates.
    """
    if start == goal:
        return trivial("greedy", start)
    tie = count()
    frontier: list[tuple[int, int, Pos]] = [(manhattan(start, goal), next(tie), start)]
    parent: dict[Pos, Pos | None] = {start: None}  # also the "reached" set
    closed: set[Pos] = set()
    expanded: list[Pos] = []
    while frontier:
        h, _, node = heapq.heappop(frontier)
        if node in closed:
            continue
        closed.add(node)
        expanded.append(node)
        if node == goal:
            yield SearchEvent(node, (), None, h)
            return found("greedy", parent, goal, expanded)
        added: list[Pos] = []
        for nb in neighbors(node):
            if nb in parent:
                continue
            parent[nb] = node
            heapq.heappush(frontier, (manhattan(nb, goal), next(tie), nb))
            added.append(nb)
        yield SearchEvent(node, tuple(added), None, h)
    return not_found("greedy", expanded)


def greedy(neighbors: NeighborFn, start: Pos, goal: Pos) -> SearchResult:
    """Run Greedy Best-First to the end and return the timed result."""
    return run(greedy_steps(neighbors, start, goal))
