"""The game scene: keyboard input, the board and the info panel (section 3.18)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from last_seen.core.game import Action, GameState, Status
from last_seen.ui.board import draw_board
from last_seen.ui.overlays import draw_debug
from last_seen.ui.panel import draw_panel

if TYPE_CHECKING:
    from last_seen.ui.app import App

KEYMAP: dict[int, Action] = {
    pygame.K_UP: Action.UP,
    pygame.K_w: Action.UP,
    pygame.K_RIGHT: Action.RIGHT,
    pygame.K_d: Action.RIGHT,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_s: Action.DOWN,
    pygame.K_LEFT: Action.LEFT,
    pygame.K_a: Action.LEFT,
    pygame.K_SPACE: Action.WAIT,
}


class GameScene:
    """One game on the main map. Input changes the state only through GameState.step()."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.debug = False
        self.restart()

    def restart(self) -> None:
        """A fresh game with the currently chosen chase algorithm."""
        self.state = GameState(self.app.level, self.app.cfg)
        self.state.set_chase_algorithm(self.app.chase_algorithm)
        self.elapsed = 0.0

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYMAP:
            self.state.step(KEYMAP[event.key])  # an illegal move returns False: nothing changes
        elif event.key == pygame.K_TAB:
            self.debug = not self.debug
        elif event.key == pygame.K_g:
            name = "greedy" if self.state.chase_algorithm == "astar" else "astar"
            self.state.set_chase_algorithm(name)
            self.app.chase_algorithm = name
        elif event.key == pygame.K_l:
            self.open_lab()
        elif event.key == pygame.K_r:
            self.restart()
        elif event.key == pygame.K_ESCAPE:
            self.app.pop()

    def open_lab(self) -> None:
        """Open the Algorithm Lab on the same map."""
        from last_seen.ui.scenes.lab_scene import LabScene

        self.app.push(LabScene(self.app))

    def update(self, dt: float) -> None:
        if self.state.status is Status.PLAYING:
            self.elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(self.app.cfg.COLORS["background"])
        overlay = (lambda s: draw_debug(s, self.state)) if self.debug else None
        draw_board(surface, self.state, self.app.sprites, debug=self.debug, under_actors=overlay)
        w, h = self.app.board_size
        panel = pygame.Rect(w, 0, surface.get_width() - w, h)
        draw_panel(surface, panel, self.state, debug=self.debug, elapsed_s=self.elapsed)
