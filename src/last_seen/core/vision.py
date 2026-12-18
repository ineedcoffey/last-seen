"""Which tiles an observer sees: cone + range + line of sight (build guide, section 3.5)."""

from __future__ import annotations

import math

from last_seen.core.geometry import has_line_of_sight, in_cone
from last_seen.core.grid import Grid, Pos


def visible_tiles(
    grid: Grid, origin: Pos, facing_deg: float | None, fov_deg: float, rng: float
) -> frozenset[Pos]:
    """All tiles the observer at origin can see.

    facing_deg=None means 360 degrees (the player). Wall tiles in view are included,
    so the fog can reveal them; tiles behind a wall are not.
    """
    fov = 360.0 if facing_deg is None else fov_deg
    facing = 0.0 if facing_deg is None else facing_deg
    r = math.floor(rng)
    seen: set[Pos] = set()
    for y in range(origin[1] - r, origin[1] + r + 1):
        for x in range(origin[0] - r, origin[0] + r + 1):
            p = (x, y)
            if not grid.in_bounds(p):
                continue
            if in_cone(origin, facing, fov, rng, p) and has_line_of_sight(grid, origin, p):
                seen.add(p)
    return frozenset(seen)
