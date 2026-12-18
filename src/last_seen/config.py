"""All tunable numbers and colours in one place (build guide, section 3.19)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

RGB = tuple[int, int, int]

# Repository root (src/last_seen/config.py -> three levels up) and the main map.
ROOT = Path(__file__).resolve().parents[2]
MAIN_MAP = ROOT / "assets" / "maps" / "main.txt"
SPRITES_DIR = ROOT / "assets" / "sprites"


def _default_colors() -> dict[str, RGB]:
    """Every UI colour. Kept here so the look can be changed without touching drawing code."""
    return {
        "background": (18, 20, 24),
        "floor": (218, 210, 194),
        "wall": (58, 62, 70),
        "hide": (120, 92, 60),
        "exit": (70, 160, 90),
        "treasure": (235, 190, 40),
        "start": (150, 150, 170),
        "player": (60, 130, 230),
        "fog": (168, 170, 178),
        "guard_cone": (230, 60, 50),
        "camera_cone": (240, 210, 40),
        "camera": (40, 40, 40),
        "sense_guard": (230, 70, 60),
        "sense_camera": (240, 200, 40),
        "belief": (40, 200, 200),
        "belief_added": (60, 220, 110),
        "belief_removed": (240, 90, 160),
        "explored_light": (255, 236, 180),
        "explored_dark": (150, 60, 10),
        "frontier": (90, 170, 255),
        "path": (20, 20, 20),
        "panel_bg": (28, 30, 36),
        "panel_text": (225, 225, 230),
        "panel_dim": (150, 150, 160),
        "panel_accent": (250, 200, 80),
        "win": (80, 200, 110),
        "lose": (230, 70, 60),
    }


# Outline colour per guard (by index), reused for its path line and panel row.
GUARD_COLORS: tuple[RGB, ...] = (
    (230, 80, 70),
    (80, 170, 240),
    (170, 110, 230),
    (240, 150, 50),
    (60, 190, 120),
)


@dataclass(frozen=True)
class Config:
    """Game settings. Frozen so a running game cannot change its rules by accident."""

    GUARD_FOV_DEG: int = 90
    GUARD_RANGE: int = 5
    CAMERA_FOV_DEG: int = 60
    CAMERA_RANGE: int = 6
    PLAYER_RANGE: int = 6
    WALK_SPEED: int = 1
    RUN_SPEED: int = 2
    SEARCH_TURNS: int = 15
    SENSE_MARGIN: int = 1
    ALARM_RESPONDERS: int = 2
    CHASE_ALGORITHM: str = "astar"
    FOG_SHOWS_LAYOUT: bool = True
    SOLVER_MAX_TURNS: int = 300
    TILE_SIZE: int = 28
    PANEL_WIDTH: int = 320
    FPS: int = 60
    COLORS: dict[str, RGB] = field(default_factory=_default_colors)


DEFAULT = Config()
