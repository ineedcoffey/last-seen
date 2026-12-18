"""Breadth-First Search (Searching.pdf, "Uninformed Search": BFS).

FIFO queue, so nodes are expanded in order of depth. Because every step costs 1, the first
time a goal is *generated* it is already at minimum depth: the early goal test is safe.
The goal may be a tile or a condition (a predicate), e.g. "a tile in the belief state".
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

from last_seen.core.grid import NeighborFn, Pos
from last_seen.core.search.base import (
    SearchEvent,
    SearchGen,
    SearchResult,
    found,
    not_found,
    run,
    trivial,
)

Goal = Pos | Callable[[Pos], bool]


def _goal_test(goal: Goal) -> Callable[[Pos], bool]:
    """Turn a goal tile into a predicate; a predicate is used as is."""
    if callable(goal):
        return goal
    return lambda p: p == goal


def bfs_steps(neighbors: NeighborFn, start: Pos, goal: Goal) -> SearchGen:
    """BFS as a step generator, with the goal test when a node is generated."""
    is_goal = _goal_test(goal)
    if is_goal(start):
        return trivial("bfs", start)
    queue: deque[Pos] = deque([start])
    parent: dict[Pos, Pos | None] = {start: None}  # also the visited set
    depth: dict[Pos, int] = {start: 0}
    expanded: list[Pos] = []
    while queue:
        node = queue.popleft()
        expanded.append(node)
        added: list[Pos] = []
        for nb in neighbors(node):
            if nb in parent:
                continue
            parent[nb] = node
            depth[nb] = depth[node] + 1
            added.append(nb)
            if is_goal(nb):
                yield SearchEvent(node, tuple(added), depth[node], None)
                return found("bfs", parent, nb, expanded)
            queue.append(nb)
        yield SearchEvent(node, tuple(added), depth[node], None)
    return not_found("bfs", expanded)


def bfs(neighbors: NeighborFn, start: Pos, goal: Goal) -> SearchResult:
    """Run BFS to the end and return the timed result."""
    return run(bfs_steps(neighbors, start, goal))
