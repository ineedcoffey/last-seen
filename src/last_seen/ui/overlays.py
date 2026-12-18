"""Debug view (Tab): search expansions, planned paths and the belief state (section 3.14).

Vision cones and the removed fog are drawn by the board in debug mode; this module adds
what the algorithms did. The legend in the panel explains every colour used here.
"""

from __future__ import annotations

import pygame

from last_seen.config import DEFAULT
from last_seen.core.game import GameState
from last_seen.core.grid import Pos
from last_seen.ui.board import board_rect, guard_color, tile_center, tile_rect

RGB = tuple[int, int, int]


def order_color(index: int, total: int) -> RGB:
    """Colour of the index-th expanded node: light for early, dark for late expansions."""
    light = DEFAULT.COLORS["explored_light"]
    dark = DEFAULT.COLORS["explored_dark"]
    t = index / (total - 1) if total > 1 else 0.0
    return (
        round(light[0] + (dark[0] - light[0]) * t),
        round(light[1] + (dark[1] - light[1]) * t),
        round(light[2] + (dark[2] - light[2]) * t),
    )


def draw_debug(surface: pygame.Surface, state: GameState) -> None:
    """Draw search expansions, belief tiles and guard paths on top of the board."""
    layer = pygame.Surface(board_rect(state).size, pygame.SRCALPHA)
    _draw_expansions(layer, state)
    _draw_belief(layer, state)
    surface.blit(layer, (0, 0))
    _draw_paths(surface, state)


def _draw_expansions(layer: pygame.Surface, state: GameState) -> None:
    """Each guard's last search: expanded tiles as inset squares, coloured by order."""
    ts = state.cfg.TILE_SIZE
    for g in state.guards:
        result = g.last_search or g.last_target_search
        if result is None:
            continue
        total = len(result.expanded)
        for i, p in enumerate(result.expanded):
            layer.fill((*order_color(i, total), 150), tile_rect(p, ts).inflate(-8, -8))


def _draw_belief(layer: pygame.Surface, state: GameState) -> None:
    """Belief tiles (cyan); added this turn (green dot); removed this turn (pink cross)."""
    belief = state.knowledge.belief
    if belief is None:
        return
    ts = state.cfg.TILE_SIZE
    colors = state.cfg.COLORS
    for p in belief.tiles:
        rect = tile_rect(p, ts)
        layer.fill((*colors["belief"], 90), rect)
        pygame.draw.rect(layer, (*colors["belief"], 230), rect, 2)
    for p in belief.last_added:
        pygame.draw.circle(layer, (*colors["belief_added"], 255), tile_center(p, ts), 4)
    for p in belief.last_removed:
        _cross(layer, p, ts, (*colors["belief_removed"], 255))


def _draw_paths(surface: pygame.Surface, state: GameState) -> None:
    """Each guard's planned path as a line in its colour, with its target marked."""
    ts = state.cfg.TILE_SIZE
    for g in state.guards:
        color = guard_color(state, g.id)
        points = [tile_center(p, ts) for p in [g.pos, *g.path]]
        if len(points) > 1:
            pygame.draw.lines(surface, color, False, points, 3)
        if g.target is not None:
            rect = tile_rect(g.target, ts).inflate(-6, -6)
            pygame.draw.rect(surface, color, rect, 2)


def _cross(layer: pygame.Surface, p: Pos, ts: int, color: tuple[int, int, int, int]) -> None:
    rect = tile_rect(p, ts).inflate(-12, -12)
    pygame.draw.line(layer, color, rect.topleft, rect.bottomright, 3)
    pygame.draw.line(layer, color, rect.topright, rect.bottomleft, 3)
