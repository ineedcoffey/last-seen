"""The player, guards and cameras as plain data (build guide, sections 3.2, 3.6, 3.7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from last_seen.config import Config
from last_seen.core.geometry import FACING_DEG
from last_seen.core.grid import Grid, Pos, direction_name, guard_neighbors
from last_seen.core.mapfile import CameraSpec, GuardSpec
from last_seen.core.search import SearchResult, route_loop


class GuardState(Enum):
    """The four guard behaviours (section 3.6)."""

    PATROL = "PATROL"
    CHASE = "CHASE"
    SEARCH = "SEARCH"
    RETURN = "RETURN"


@dataclass
class Player:
    """The thief."""

    pos: Pos
    has_treasure: bool = False
    hidden: bool = False
    entered_hide_this_turn: bool = False


@dataclass
class Guard:
    """A guard with its patrol loop and its current plan."""

    id: str
    pos: Pos
    facing: str
    loop: tuple[Pos, ...]
    loop_index: int = 0
    resume_index: int = 0  # loop index to go back to after a chase or search
    state: GuardState = GuardState.PATROL
    responding: bool = False  # True while answering a camera alarm
    target: Pos | None = None
    path: list[Pos] = field(default_factory=list)
    search_turns: int = 0
    last_search: SearchResult | None = None  # last path computation this turn
    last_target_search: SearchResult | None = None  # last BFS target choice while searching
    sees_player: bool = False

    @classmethod
    def from_spec(cls, spec: GuardSpec, grid: Grid) -> Guard:
        """Place a guard on its first waypoint, facing the next tile of its loop."""
        loop = route_loop(guard_neighbors(grid), spec.route)
        facing = direction_name(loop[0], loop[1]) if len(loop) > 1 else "S"
        return cls(spec.id, loop[0], facing, loop)


@dataclass
class Camera:
    """A wall-mounted camera. offset is relative to facing, within sweep_min..sweep_max."""

    id: str
    wall: Pos
    facing: str
    eye: Pos
    sweep_min: int
    sweep_max: int
    step: int
    fov: int
    offset: float
    direction: int  # +1 toward sweep_max, -1 toward sweep_min
    tracking: bool = False

    @classmethod
    def from_spec(cls, spec: CameraSpec, cfg: Config) -> Camera:
        """A camera starts at sweep_min, moving toward sweep_max."""
        fov = spec.fov if spec.fov is not None else cfg.CAMERA_FOV_DEG
        return cls(
            spec.id,
            spec.wall,
            spec.facing,
            spec.eye,
            spec.sweep_min,
            spec.sweep_max,
            spec.step,
            fov,
            float(spec.sweep_min),
            1,
        )

    @property
    def angle(self) -> float:
        """Absolute viewing direction in degrees."""
        return (FACING_DEG[self.facing] + self.offset) % 360
