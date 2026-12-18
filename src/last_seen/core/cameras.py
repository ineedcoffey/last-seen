"""Camera sweep, tracking aim and view (build guide, section 3.7)."""

from __future__ import annotations

from last_seen.config import Config
from last_seen.core.actors import Camera
from last_seen.core.geometry import FACING_DEG, angle_to, signed_angle_diff
from last_seen.core.grid import Grid, Pos
from last_seen.core.vision import visible_tiles


def sweep(cam: Camera) -> None:
    """Move the offset one step; at a limit clamp and reverse direction."""
    cam.offset += cam.step * cam.direction
    if cam.offset >= cam.sweep_max:
        cam.offset, cam.direction = float(cam.sweep_max), -1
    elif cam.offset <= cam.sweep_min:
        cam.offset, cam.direction = float(cam.sweep_min), 1


def aim_at(cam: Camera, target: Pos) -> None:
    """Point the camera at target, clamped to its sweep limits.

    signed_angle_diff handles the 0/360 wrap, so a north-facing camera (270) aims correctly
    at targets to its north-east (angle ~315) and north-west (angle ~225).
    """
    if target == cam.eye:
        return
    wanted = signed_angle_diff(FACING_DEG[cam.facing], angle_to(cam.eye, target))
    cam.offset = float(min(max(wanted, cam.sweep_min), cam.sweep_max))


def camera_view(cam: Camera, grid: Grid, cfg: Config) -> frozenset[Pos]:
    """Tiles the camera sees from its eye tile."""
    return visible_tiles(grid, cam.eye, cam.angle, cam.fov, cfg.CAMERA_RANGE)
