"""Camera alarm: which guards respond (build guide, section 3.8)."""

from __future__ import annotations

from collections.abc import Mapping

from last_seen.core.grid import NeighborFn, Pos
from last_seen.core.search import bfs_steps


def nearest_guards(
    neighbors: NeighborFn, source: Pos, guard_positions: Mapping[str, Pos], k: int
) -> list[str]:
    """The k guards nearest to source by *walking* distance, found with one BFS.

    BFS (Searching.pdf, "Uninformed Search") expands tiles in order of walking distance,
    so the order in which it reaches the guards' tiles is their order by distance.
    Guards at the same distance are ordered by id; unreachable guards are skipped.
    """
    by_tile: dict[Pos, list[str]] = {}
    for gid, pos in guard_positions.items():
        by_tile.setdefault(pos, []).append(gid)

    found: list[tuple[int, str]] = []  # (walking distance, guard id)
    # The goal never matches, so the BFS keeps expanding; we stop it ourselves once the
    # k-th guard is found and the BFS has moved past that distance (all ties collected).
    for event in bfs_steps(neighbors, source, lambda _p: False):
        depth = event.g if event.g is not None else 0
        if len(found) >= k and depth > found[k - 1][0]:
            break
        found.extend((depth, gid) for gid in by_tile.get(event.expanded, []))
        found.sort()
    return [gid for _, gid in found[:k]]
