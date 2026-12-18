"""Drawing the map: static layer, cones, fog, sensing glows, actors, end message.

Reads GameState only. Section 3.13 (fog), 3.11 (sensing) and section 8 (visuals).
"""

from __future__ import annotations

import math
from collections.abc import Callable

import pygame

from last_seen.config import GUARD_COLORS, Config
from last_seen.core.actors import Camera, Guard
from last_seen.core.game import GameState, Status
from last_seen.core.grid import DIRS, Grid, Pos, Tile
from last_seen.ui.assets import SpriteBank
from last_seen.ui.text import draw_text

_static_cache: dict[tuple[int, int, int], pygame.Surface] = {}


def guard_color(state: GameState, guard_id: str) -> tuple[int, int, int]:
    """Each guard's colour, by its position in the id-sorted guard list."""
    index = next(i for i, g in enumerate(state.guards) if g.id == guard_id)
    return GUARD_COLORS[index % len(GUARD_COLORS)]


def tile_rect(p: Pos, ts: int) -> pygame.Rect:
    """Screen rectangle of tile p."""
    return pygame.Rect(p[0] * ts, p[1] * ts, ts, ts)


def tile_center(p: Pos, ts: int) -> tuple[int, int]:
    """Screen centre of tile p."""
    return (p[0] * ts + ts // 2, p[1] * ts + ts // 2)


def board_rect(state: GameState) -> pygame.Rect:
    """The board's area on screen (top-left corner, grid size times tile size)."""
    ts = state.cfg.TILE_SIZE
    return pygame.Rect(0, 0, state.grid.width * ts, state.grid.height * ts)


def draw_board(
    surface: pygame.Surface,
    state: GameState,
    sprites: SpriteBank,
    *,
    debug: bool,
    under_actors: Callable[[pygame.Surface], None] | None = None,
) -> None:
    """Draw the whole board at the top-left of surface.

    under_actors (e.g. the debug overlays) is drawn after the map and cones but before the
    actors, so guards and the player always stay visible on top.
    """
    cfg = state.cfg
    surface.blit(static_layer(state.grid, cfg, sprites), (0, 0))
    if not state.player.has_treasure:
        _draw_treasure(surface, state.level.treasure, cfg, sprites)
    view = state.player_view()
    _draw_cones(surface, state, None if debug else view)
    if not debug:
        _draw_fog(surface, state, view)
    _draw_sensing(surface, state)
    if under_actors is not None:
        under_actors(surface)
    for cam in state.cameras:
        if debug or cam.wall in view:
            _draw_camera(surface, cam, cfg, sprites)
    for g in state.guards:
        if debug or g.pos in view:
            _draw_guard(surface, state, g, sprites)
    _draw_player(surface, state, sprites)
    if state.status is not Status.PLAYING:
        _draw_message(surface, state)


def static_layer(grid: Grid, cfg: Config, sprites: SpriteBank) -> pygame.Surface:
    """Walls, floor, hiding spots and the exit never change: draw them once and cache."""
    key = (id(grid), cfg.TILE_SIZE, id(sprites))
    if key in _static_cache:
        return _static_cache[key]
    ts = cfg.TILE_SIZE
    layer = pygame.Surface((grid.width * ts, grid.height * ts))
    colors = cfg.COLORS
    for y in range(grid.height):
        for x in range(grid.width):
            p = (x, y)
            rect = tile_rect(p, ts)
            tile = grid.tile(p)
            if tile is Tile.WALL:
                _blit_or_fill(layer, sprites.get("wall"), rect, colors["wall"])
                continue
            _blit_or_fill(layer, sprites.get("floor"), rect, colors["floor"])
            pygame.draw.rect(layer, _shade(colors["floor"], -12), rect, 1)  # faint tile grid
            if tile is Tile.HIDE:
                _draw_hide(layer, rect, colors, sprites)
            elif tile is Tile.EXIT:
                _blit_or_shape(layer, sprites.get("exit"), rect, colors["exit"], "exit")
    _static_cache[key] = layer
    return layer


def _blit_or_fill(
    surface: pygame.Surface,
    image: pygame.Surface | None,
    rect: pygame.Rect,
    color: tuple[int, int, int],
) -> None:
    if image is not None:
        surface.blit(image, rect)
    else:
        surface.fill(color, rect)


def _blit_or_shape(
    surface: pygame.Surface,
    image: pygame.Surface | None,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    kind: str,
) -> None:
    if image is not None:
        surface.blit(image, rect)
        return
    inner = rect.inflate(-6, -6)
    pygame.draw.rect(surface, color, inner, border_radius=3)
    if kind == "exit":  # a door with a little arrow
        cx, cy = inner.center
        pygame.draw.polygon(
            surface, (240, 255, 240), [(cx - 4, cy - 5), (cx + 5, cy), (cx - 4, cy + 5)]
        )


def _draw_hide(
    surface: pygame.Surface, rect: pygame.Rect, colors: dict, sprites: SpriteBank
) -> None:
    """A hiding spot: a wardrobe/crate sprite, or a brown box with planks."""
    image = sprites.get("hide")
    if image is not None:
        surface.blit(image, rect)
        return
    inner = rect.inflate(-4, -4)
    pygame.draw.rect(surface, colors["hide"], inner, border_radius=2)
    pygame.draw.rect(surface, _shade(colors["hide"], -40), inner, 2, border_radius=2)
    pygame.draw.line(surface, _shade(colors["hide"], -40), inner.midtop, inner.midbottom, 2)


def _draw_treasure(surface: pygame.Surface, p: Pos, cfg: Config, sprites: SpriteBank) -> None:
    ts = cfg.TILE_SIZE
    image = sprites.get("treasure")
    if image is not None:
        surface.blit(image, tile_rect(p, ts))
        return
    cx, cy = tile_center(p, ts)
    gold = cfg.COLORS["treasure"]
    pygame.draw.circle(surface, gold, (cx, cy), ts // 3)
    pygame.draw.circle(surface, _shade(gold, -70), (cx, cy), ts // 3, 2)
    pygame.draw.circle(surface, (255, 245, 190), (cx - 3, cy - 3), ts // 10)


def _draw_cones(surface: pygame.Surface, state: GameState, only: frozenset[Pos] | None) -> None:
    """Tint every observer's visible tiles (guards red, cameras yellow).

    only=None draws everything (debug); otherwise just the tiles the player can see.
    """
    ts = state.cfg.TILE_SIZE
    overlay = pygame.Surface(board_rect(state).size, pygame.SRCALPHA)
    guard_ids = {g.id for g in state.guards}
    for oid, tiles in state.observer_views().items():
        color = state.cfg.COLORS["guard_cone" if oid in guard_ids else "camera_cone"]
        for p in tiles:
            if (only is None or p in only) and not state.grid.is_wall(p):
                overlay.fill((*color, 55), tile_rect(p, ts))
    surface.blit(overlay, (0, 0))


def _draw_fog(surface: pygame.Surface, state: GameState, view: frozenset[Pos]) -> None:
    """Light grey fog over every tile the player cannot see right now."""
    ts = state.cfg.TILE_SIZE
    alpha = 185 if state.cfg.FOG_SHOWS_LAYOUT else 255
    fog = pygame.Surface(board_rect(state).size, pygame.SRCALPHA)
    fog.fill((*state.cfg.COLORS["fog"], alpha))
    for p in view:
        fog.fill((0, 0, 0, 0), tile_rect(p, ts))
    surface.blit(fog, (0, 0))


def _draw_sensing(surface: pygame.Surface, state: GameState) -> None:
    """A soft glow on observers the player cannot see but is close to (early warning)."""
    ts = state.cfg.TILE_SIZE
    for kind, _oid, p in state.sensed():
        color = state.cfg.COLORS["sense_guard" if kind == "guard" else "sense_camera"]
        glow = pygame.Surface((ts * 2, ts * 2), pygame.SRCALPHA)
        for r, a in ((ts, 50), (ts * 3 // 4, 80), (ts // 2, 120)):
            pygame.draw.circle(glow, (*color, a), (ts, ts), r)
        cx, cy = tile_center(p, ts)
        surface.blit(glow, (cx - ts, cy - ts))


def _draw_camera(surface: pygame.Surface, cam: Camera, cfg: Config, sprites: SpriteBank) -> None:
    """A small device on the edge of its wall tile, on the facing side, with a lens line."""
    ts = cfg.TILE_SIZE
    rect = tile_rect(cam.wall, ts)
    dx, dy = DIRS[cam.facing]
    cx = rect.centerx + dx * (ts // 2 - 5)
    cy = rect.centery + dy * (ts // 2 - 5)
    image = sprites.get("camera", cam.facing)
    if image is not None:
        small = pygame.transform.smoothscale(image, (ts * 2 // 3, ts * 2 // 3))
        surface.blit(small, small.get_rect(center=(cx, cy)))
    else:
        body = pygame.Rect(0, 0, 12, 12)
        body.center = (cx, cy)
        pygame.draw.rect(surface, cfg.COLORS["camera"], body, border_radius=3)
        pygame.draw.rect(surface, cfg.COLORS["camera_cone"], body, 2, border_radius=3)
    angle = math.radians(cam.angle)
    end = (cx + math.cos(angle) * ts * 0.7, cy + math.sin(angle) * ts * 0.7)
    lens = (230, 60, 50) if cam.tracking else (30, 30, 30)
    pygame.draw.line(surface, lens, (cx, cy), end, 3)


def _draw_guard(surface: pygame.Surface, state: GameState, g: Guard, sprites: SpriteBank) -> None:
    ts = state.cfg.TILE_SIZE
    center = tile_center(g.pos, ts)
    color = guard_color(state, g.id)
    image = sprites.get("guard", g.facing)
    if image is not None:
        surface.blit(image, image.get_rect(center=center))
    else:
        pygame.draw.circle(surface, (60, 60, 75), center, ts // 2 - 3)
        dx, dy = DIRS[g.facing]
        nose = (center[0] + dx * (ts // 2 - 3), center[1] + dy * (ts // 2 - 3))
        pygame.draw.line(surface, (250, 250, 250), center, nose, 3)
    pygame.draw.circle(surface, color, center, ts // 2 - 1, 2)


def _draw_player(surface: pygame.Surface, state: GameState, sprites: SpriteBank) -> None:
    ts = state.cfg.TILE_SIZE
    center = tile_center(state.player.pos, ts)
    image = sprites.get("player")
    if image is not None:
        if state.player.hidden:
            image = image.copy()
            image.set_alpha(110)
        surface.blit(image, image.get_rect(center=center))
    else:
        color = state.cfg.COLORS["player"]
        layer = pygame.Surface((ts, ts), pygame.SRCALPHA)
        alpha = 110 if state.player.hidden else 255
        pygame.draw.circle(layer, (*color, alpha), (ts // 2, ts // 2), ts // 2 - 4)
        pygame.draw.circle(layer, (255, 255, 255, alpha), (ts // 2, ts // 2), ts // 2 - 4, 2)
        surface.blit(layer, (center[0] - ts // 2, center[1] - ts // 2))
    if state.player.has_treasure:
        pygame.draw.circle(surface, state.cfg.COLORS["treasure"], (center[0] + 7, center[1] - 7), 4)


def _draw_message(surface: pygame.Surface, state: GameState) -> None:
    """Win or lose box in the middle of the board."""
    won = state.status is Status.WON
    title = "You escaped with the treasure!" if won else "Caught!"
    color = state.cfg.COLORS["win" if won else "lose"]
    box = pygame.Rect(0, 0, 460, 120)
    box.center = board_rect(state).center
    shade = pygame.Surface(box.size, pygame.SRCALPHA)
    shade.fill((15, 15, 20, 225))
    surface.blit(shade, box)
    pygame.draw.rect(surface, color, box, 3, border_radius=6)
    draw_text(surface, title, (box.centerx, box.centery - 20), 42, color, center=True)
    hint = f"Turn {state.turn}  -  R: restart   Esc: menu"
    draw_text(surface, hint, (box.centerx, box.centery + 25), 26, (230, 230, 230), center=True)


def _shade(color: tuple[int, int, int], amount: int) -> tuple[int, int, int]:
    """Lighter (positive) or darker (negative) version of a colour."""
    return tuple(max(0, min(255, c + amount)) for c in color)  # type: ignore[return-value]
