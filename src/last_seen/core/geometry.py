"""Angles, Bresenham lines, line of sight and cone tests (build guide, section 3.5).

Angle convention: degrees in [0, 360), 0 = east, 90 = south, 180 = west, 270 = north,
because screen y grows downward. This is geometry, not a search algorithm.
"""

from __future__ import annotations

import math

from last_seen.core.grid import Grid, Pos, euclid

FACING_DEG: dict[str, int] = {"E": 0, "S": 90, "W": 180, "N": 270}

# Float tolerance so a tile exactly on a cone edge (e.g. 45 degrees) counts as inside.
_EPS = 1e-9


def line_cells(a: Pos, b: Pos) -> list[Pos]:
    """Bresenham's line from a to b, both ends included."""
    x0, y0 = a
    x1, y1 = b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    cells: list[Pos] = []
    while True:
        cells.append((x0, y0))
        if (x0, y0) == (x1, y1):
            return cells
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def has_line_of_sight(grid: Grid, a: Pos, b: Pos) -> bool:
    """True if no wall lies strictly between a and b on the Bresenham line.

    The endpoints are not checked, so a wall tile itself can be seen (fog shows it).
    """
    return not any(grid.is_wall(p) for p in line_cells(a, b)[1:-1])


def angle_to(a: Pos, b: Pos) -> float:
    """Direction from a to b in degrees [0, 360)."""
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 360


def signed_angle_diff(a_deg: float, b_deg: float) -> float:
    """The turn from a to b, in (-180, 180]. Handles the 0/360 wrap (e.g. 350 -> 10 is +20)."""
    d = (b_deg - a_deg) % 360
    return d - 360 if d > 180 else d


def in_cone(origin: Pos, facing_deg: float, fov_deg: float, rng: float, target: Pos) -> bool:
    """Range (Euclidean) and angle test only; line of sight is checked separately."""
    if origin == target:
        return True
    if euclid(origin, target) > rng + _EPS:
        return False
    if fov_deg >= 360:
        return True
    return abs(signed_angle_diff(facing_deg, angle_to(origin, target))) <= fov_deg / 2 + _EPS
