"""Shared types of every search algorithm (build guide, section 4).

Each algorithm is written once, as a *step generator*: it yields one SearchEvent per
expanded node and returns a SearchResult. The game, the Algorithm Lab and the
experiments all run the same generator, so what is shown is what the game uses.
"""

from __future__ import annotations

import time
from collections.abc import Generator
from dataclasses import dataclass, replace

from last_seen.core.grid import Pos


@dataclass(frozen=True)
class SearchEvent:
    """One expansion: the node taken from the frontier and the nodes it added to it.

    g = cost from the start (A*) or depth (BFS); h = heuristic (A*, Greedy). None if unused.
    """

    expanded: Pos
    added: tuple[Pos, ...]
    g: int | None
    h: int | None


@dataclass(frozen=True)
class SearchResult:
    """Outcome of one search. expanded = the expansion order (ziyaret sırası)."""

    algorithm: str
    path: tuple[Pos, ...] | None
    expanded: tuple[Pos, ...]
    cost: int | None
    time_ms: float

    @property
    def found(self) -> bool:
        """True if a path was found."""
        return self.path is not None

    @property
    def nodes_expanded(self) -> int:
        """How many nodes were expanded: the main measure of search effort."""
        return len(self.expanded)


SearchGen = Generator[SearchEvent, None, SearchResult]


def run(gen: SearchGen) -> SearchResult:
    """Drain a step generator and return its result, timed with perf_counter."""
    t0 = time.perf_counter()
    while True:
        try:
            next(gen)
        except StopIteration as stop:
            result: SearchResult = stop.value
            break
    return replace(result, time_ms=(time.perf_counter() - t0) * 1000.0)


def reconstruct(parent: dict[Pos, Pos | None], goal: Pos) -> tuple[Pos, ...]:
    """Follow parent links from the goal back to the start, then reverse."""
    path: list[Pos] = []
    node: Pos | None = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    return tuple(reversed(path))


def found(
    algorithm: str, parent: dict[Pos, Pos | None], goal: Pos, expanded: list[Pos]
) -> SearchResult:
    """Build the result of a successful search (time is filled in by run())."""
    path = reconstruct(parent, goal)
    return SearchResult(algorithm, path, tuple(expanded), len(path) - 1, 0.0)


def not_found(algorithm: str, expanded: list[Pos]) -> SearchResult:
    """Build the result of a search that exhausted its frontier."""
    return SearchResult(algorithm, None, tuple(expanded), None, 0.0)


def trivial(algorithm: str, start: Pos) -> SearchResult:
    """Start equals goal: path (start,), cost 0, nothing expanded."""
    return SearchResult(algorithm, (start,), (), 0, 0.0)
