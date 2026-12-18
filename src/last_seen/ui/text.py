"""Fonts and text drawing shared by every scene."""

from __future__ import annotations

import pygame

RGB = tuple[int, int, int]
_fonts: dict[int, pygame.font.Font] = {}


def font(size: int) -> pygame.font.Font:
    """pygame's built-in font at the given size (always available, cached)."""
    if size not in _fonts:
        if not pygame.font.get_init():
            pygame.font.init()
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    size: int,
    color: RGB,
    *,
    center: bool = False,
) -> pygame.Rect:
    """Render one line of text; pos is the top-left corner (or the centre if center=True)."""
    image = font(size).render(text, True, color)
    rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
    surface.blit(image, rect)
    return rect
