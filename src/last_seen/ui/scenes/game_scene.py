"""The game scene: keyboard input, the board and the info panel (section 3.18)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from last_seen.core.game import Action, GameState, Status
from last_seen.core.search import DISPLAY_NAMES
from last_seen.ui.board import draw_board
from last_seen.ui.text import draw_text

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
        """The Algorithm Lab is added in Task 14."""

    def update(self, dt: float) -> None:
        if self.state.status is Status.PLAYING:
            self.elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(self.app.cfg.COLORS["background"])
        draw_board(surface, self.state, self.app.sprites, debug=self.debug)
        self.draw_panel(surface)

    def draw_panel(self, surface: pygame.Surface) -> None:
        """A minimal panel; the full info panel arrives in Task 13."""
        colors = self.app.cfg.COLORS
        x = self.app.board_size[0] + 16
        draw_text(surface, "LAST SEEN", (x, 16), 40, colors["panel_accent"])
        draw_text(surface, f"Turn {self.state.turn}", (x, 60), 28, colors["panel_text"])
        algo = DISPLAY_NAMES[self.state.chase_algorithm]
        draw_text(surface, f"Chase: {algo}", (x, 90), 28, colors["panel_text"])
