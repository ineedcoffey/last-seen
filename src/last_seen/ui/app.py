"""The window, the main loop and the scene stack."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Protocol

import pygame

from last_seen.config import DEFAULT, MAIN_MAP, SPRITES_DIR, Config
from last_seen.core.mapfile import load_level
from last_seen.ui.assets import SpriteBank


class Scene(Protocol):
    """One screen of the game (menu, game, lab). The app forwards events and draws it."""

    def handle(self, event: pygame.event.Event) -> None: ...

    def update(self, dt: float) -> None: ...

    def draw(self, surface: pygame.Surface) -> None: ...


class App:
    """Owns the window and a stack of scenes; the top scene is the active one."""

    def __init__(self, cfg: Config = DEFAULT, level_path: Path = MAIN_MAP) -> None:
        pygame.init()
        pygame.display.set_caption("Last Seen")
        self.cfg = cfg
        self.level = load_level(level_path)
        ts = cfg.TILE_SIZE
        self.board_size = (self.level.grid.width * ts, self.level.grid.height * ts)
        size = (self.board_size[0] + cfg.PANEL_WIDTH, self.board_size[1])
        # SCALED: we always draw at this size and SDL scales it (with mouse mapping) to the
        # window or the whole screen, so a bigger window or fullscreen needs no other code.
        self.screen = pygame.display.set_mode(size, pygame.SCALED | pygame.RESIZABLE)
        self.fullscreen = False
        self.sprites = SpriteBank.load(SPRITES_DIR, ts)
        self.chase_algorithm = cfg.CHASE_ALGORITHM
        self.clock = pygame.time.Clock()
        self.running = True
        self.scenes: list[Scene] = []
        from last_seen.ui.scenes.menu import MenuScene  # scenes import App: avoid a cycle

        self.push(MenuScene(self))

    @property
    def scene(self) -> Scene:
        """The active (top) scene."""
        return self.scenes[-1]

    def push(self, scene: Scene) -> None:
        """Open a scene on top of the current one."""
        self.scenes.append(scene)

    def pop(self) -> None:
        """Close the active scene; closing the last one quits."""
        self.scenes.pop()
        if not self.scenes:
            self.running = False

    def quit(self) -> None:
        """Stop the main loop."""
        self.running = False

    def toggle_fullscreen(self) -> None:
        """Switch between the window and fullscreen; the drawing size stays the same."""
        with contextlib.suppress(pygame.error):  # headless (dummy) driver: no real screen
            pygame.display.toggle_fullscreen()
        self.fullscreen = not self.fullscreen

    def frame(self, events: list[pygame.event.Event], dt: float) -> None:
        """Process one frame: events, update, draw. Used by run() and by headless tests."""
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif _is_fullscreen_key(event):
                self.toggle_fullscreen()
            elif self.scenes:
                self.scene.handle(event)
        if not self.running or not self.scenes:
            return
        self.scene.update(dt)
        self.scene.draw(self.screen)

    def run(self) -> None:
        """The main loop: one frame per tick until the window closes."""
        while self.running:
            dt = self.clock.tick(self.cfg.FPS) / 1000.0
            self.frame(pygame.event.get(), dt)
            pygame.display.flip()
        pygame.quit()


def _is_fullscreen_key(event: pygame.event.Event) -> bool:
    """F11, or Cmd+F / Ctrl+F (macOS may keep F11 for itself). Plain F stays a scene key."""
    if event.type != pygame.KEYDOWN:
        return False
    if event.key == pygame.K_F11:
        return True
    return event.key == pygame.K_f and bool(event.mod & (pygame.KMOD_META | pygame.KMOD_CTRL))
