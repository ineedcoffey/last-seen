"""Load and validate map files (build guide, section 5.1).

Format: sections `[grid]`, `[guards]`, `[cameras]`. Comments start with ';'
(never '#', because '#' is a wall). Every error names the line it was found on.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from last_seen.core.grid import DIRS, Grid, Pos, Tile, guard_neighbors
from last_seen.core.search import route_loop


class MapFormatError(ValueError):
    """A map file that breaks the format or the design rules."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")
        self.line = line


@dataclass(frozen=True)
class GuardSpec:
    """A guard as written in the map: an id and its patrol waypoints (a loop)."""

    id: str
    route: tuple[Pos, ...]


@dataclass(frozen=True)
class CameraSpec:
    """A wall-mounted camera as written in the map."""

    id: str
    wall: Pos
    facing: str
    sweep_min: int
    sweep_max: int
    step: int
    fov: int | None

    @property
    def eye(self) -> Pos:
        """The floor tile in front of the wall; vision is computed from here."""
        dx, dy = DIRS[self.facing]
        return (self.wall[0] + dx, self.wall[1] + dy)


@dataclass(frozen=True)
class Level:
    """A validated level: the grid plus the actors placed on it."""

    name: str
    grid: Grid
    start: Pos
    treasure: Pos
    exit: Pos
    guards: tuple[GuardSpec, ...]
    cameras: tuple[CameraSpec, ...]


Line = tuple[int, str]  # (line number, text without comment)


def load_level(path: Path) -> Level:
    """Read and validate a map file; the level is named after the file."""
    return parse_level(path.read_text(encoding="utf-8"), name=path.stem)


def parse_level(text: str, name: str = "level") -> Level:
    """Parse map text into a Level, raising MapFormatError on any problem."""
    sections = _split_sections(text)
    if "grid" not in sections:
        raise MapFormatError(1, "missing [grid] section")
    grid_lines = sections["grid"]
    grid = _parse_grid(grid_lines)
    header = grid_lines[0][0] - 1 if grid_lines else 1
    start, treasure, exit_ = _find_specials(grid, grid_lines, header)

    seen_ids: set[str] = set()
    guards = tuple(_parse_guard(ln, s, grid, seen_ids) for ln, s in sections.get("guards", []))
    cameras = tuple(_parse_camera(ln, s, grid, seen_ids) for ln, s in sections.get("cameras", []))
    for spec, (number, _) in zip(guards, sections.get("guards", []), strict=True):
        _check_route_connected(number, spec, grid)
    return Level(name, grid, start, treasure, exit_, guards, cameras)


def _split_sections(text: str) -> dict[str, list[Line]]:
    """Group non-empty, comment-free lines by section name."""
    sections: dict[str, list[Line]] = {}
    current: str | None = None
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().lower()
            if current not in ("grid", "guards", "cameras"):
                raise MapFormatError(number, f"unknown section [{current}]")
            if current in sections:
                raise MapFormatError(number, f"section [{current}] appears twice")
            sections[current] = []
            continue
        if current is None:
            raise MapFormatError(number, "text before the first section")
        sections[current].append((number, line))
    return sections


def _parse_grid(lines: list[Line]) -> Grid:
    """Check characters, rectangle shape and wall border, then build the Grid."""
    if not lines:
        raise MapFormatError(1, "the [grid] section is empty")
    valid = {t.value for t in Tile}
    width = len(lines[0][1])
    for number, row in lines:
        bad = [ch for ch in row if ch not in valid]
        if bad:
            raise MapFormatError(number, f"unknown tile character {bad[0]!r}")
        if len(row) != width:
            raise MapFormatError(number, f"row has {len(row)} tiles, expected {width}")
    last = len(lines) - 1
    for i, (number, row) in enumerate(lines):
        border_row = i in (0, last)
        if (border_row and set(row) != {"#"}) or row[0] != "#" or row[-1] != "#":
            raise MapFormatError(number, "the outer border must be all walls")
    return Grid([row for _, row in lines])


def _find_specials(grid: Grid, lines: list[Line], header: int) -> tuple[Pos, Pos, Pos]:
    """Exactly one start and one treasure, at most one exit (default: the start)."""

    def line_of(p: Pos) -> int:
        return lines[p[1]][0]

    found: dict[Tile, Pos] = {}
    for tile, allow_none in ((Tile.START, False), (Tile.TREASURE, False), (Tile.EXIT, True)):
        ps = grid.positions(tile)
        if len(ps) > 1:
            raise MapFormatError(line_of(ps[1]), f"more than one {tile.value!r} tile")
        if not ps and not allow_none:
            raise MapFormatError(header, f"the grid has no {tile.value!r} tile")
        if ps:
            found[tile] = ps[0]
    start = found[Tile.START]
    return start, found[Tile.TREASURE], found.get(Tile.EXIT, start)


def _parse_entry(number: int, line: str, seen_ids: set[str]) -> tuple[str, list[str]]:
    """Split `id = a b c` into the id and its value tokens; ids are unique across sections."""
    if "=" not in line:
        raise MapFormatError(number, "expected 'id = ...'")
    key, value = (part.strip() for part in line.split("=", 1))
    if not key:
        raise MapFormatError(number, "missing id")
    if key in seen_ids:
        raise MapFormatError(number, f"duplicate id {key!r}")
    seen_ids.add(key)
    return key, value.split()


def _parse_pos(number: int, text: str) -> Pos:
    """Parse 'x,y'."""
    try:
        x, y = (int(v) for v in text.split(","))
    except ValueError:
        raise MapFormatError(number, f"bad position {text!r}, expected x,y") from None
    return (x, y)


def _parse_guard(number: int, line: str, grid: Grid, seen_ids: set[str]) -> GuardSpec:
    """`g1 = 5,3 15,3 15,8` — waypoints on walkable, non-hiding tiles."""
    gid, tokens = _parse_entry(number, line, seen_ids)
    if not tokens:
        raise MapFormatError(number, f"guard {gid} has no waypoints")
    route = tuple(_parse_pos(number, t) for t in tokens)
    for p in route:
        if grid.is_wall(p):
            raise MapFormatError(number, f"waypoint {p} of {gid} is a wall")
        if grid.tile(p) is Tile.HIDE:
            raise MapFormatError(number, f"waypoint {p} of {gid} is a hiding spot")
    return GuardSpec(gid, route)


def _parse_camera(number: int, line: str, grid: Grid, seen_ids: set[str]) -> CameraSpec:
    """`c1 = wall:20,0 facing:S sweep:-40..40 step:10 [fov:50]`."""
    cid, tokens = _parse_entry(number, line, seen_ids)
    fields: dict[str, str] = {}
    for token in tokens:
        key, sep, value = token.partition(":")
        if not sep:
            raise MapFormatError(number, f"bad camera field {token!r}, expected key:value")
        fields[key] = value
    missing = {"wall", "facing", "sweep", "step"} - fields.keys()
    if missing:
        raise MapFormatError(number, f"camera {cid} is missing {sorted(missing)}")
    unknown = fields.keys() - {"wall", "facing", "sweep", "step", "fov"}
    if unknown:
        raise MapFormatError(number, f"camera {cid} has unknown fields {sorted(unknown)}")

    wall = _parse_pos(number, fields["wall"])
    facing = fields["facing"].upper()
    if facing not in DIRS:
        raise MapFormatError(number, f"facing must be N, E, S or W, not {fields['facing']!r}")
    try:
        lo_text, hi_text = fields["sweep"].split("..")
        sweep_min, sweep_max = int(lo_text), int(hi_text)
        step = int(fields["step"])
        fov = int(fields["fov"]) if "fov" in fields else None
    except ValueError:
        raise MapFormatError(number, f"bad number in camera {cid}") from None

    spec = CameraSpec(cid, wall, facing, sweep_min, sweep_max, step, fov)
    if not grid.in_bounds(wall) or grid.tile(wall) is not Tile.WALL:
        raise MapFormatError(number, f"camera {cid} must be mounted on a wall tile")
    if not grid.walkable(spec.eye):
        raise MapFormatError(number, f"camera {cid} faces a wall (eye tile {spec.eye})")
    if not (-90 <= sweep_min <= 90 and -90 <= sweep_max <= 90):
        raise MapFormatError(number, "sweep limits must lie within -90..90")
    if sweep_min > sweep_max:
        raise MapFormatError(number, "sweep min is larger than sweep max")
    if step <= 0:
        raise MapFormatError(number, "step must be positive")
    if fov is not None and not 0 < fov <= 180:
        raise MapFormatError(number, "fov must lie within 1..180")
    return spec


def _check_route_connected(number: int, spec: GuardSpec, grid: Grid) -> None:
    """Consecutive waypoints (and last -> first) must be connected for guards (no hiding tiles)."""
    try:
        route_loop(guard_neighbors(grid), spec.route)
    except ValueError as err:
        raise MapFormatError(number, f"guard {spec.id}: {err}") from None
