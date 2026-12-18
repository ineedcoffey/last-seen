"""Sprite loading with a shape fallback (build guide, section 8).

Sprites come from Kenney's "Top-down Shooter" pack (CC0). Every sprite is optional:
get() returns None for a missing one and the board draws shapes instead, so the game
runs even without the sprite folder.
"""

from __future__ import annotations

from pathlib import Path

import pygame

SPRITE_NAMES = ("floor", "wall", "player", "guard", "hide", "exit", "treasure", "camera")

# Kenney's characters look to the right (east). pygame rotates counter-clockwise.
_ROTATION = {"E": 0, "N": 90, "W": 180, "S": -90}


class SpriteBank:
    """Sprites scaled to the tile size, with rotated copies cached per facing."""

    def __init__(self, base: dict[str, pygame.Surface]) -> None:
        self._base = base
        self._cache: dict[tuple[str, str], pygame.Surface] = {}

    @classmethod
    def load(cls, folder: Path, tile_size: int) -> SpriteBank:
        """Load `<name>.png` for every known name that exists in folder."""
        base: dict[str, pygame.Surface] = {}
        for name in SPRITE_NAMES:
            path = folder / f"{name}.png"
            if not path.is_file():
                continue
            image = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                image = image.convert_alpha()
            base[name] = pygame.transform.smoothscale(image, (tile_size, tile_size))
        return cls(base)

    def get(self, name: str, facing: str | None = None) -> pygame.Surface | None:
        """The sprite, rotated to facing (N/E/S/W) if given; None if it was not loaded."""
        image = self._base.get(name)
        if image is None or facing is None or facing == "E":
            return image
        key = (name, facing)
        if key not in self._cache:
            self._cache[key] = pygame.transform.rotate(image, _ROTATION[facing])
        return self._cache[key]
