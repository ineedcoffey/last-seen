"""Main menu: Start game, chase algorithm, Algorithm Lab, Quit (section 3.18)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from last_seen.core.search import DISPLAY_NAMES
from last_seen.ui.text import draw_text

if TYPE_CHECKING:
    from last_seen.ui.app import App

START, ALGORITHM, LAB, QUIT = range(4)


class MenuScene:
    """Keyboard (arrows/WASD + Enter) and mouse menu."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.selected = START
        self._item_rects: list[pygame.Rect] = []

    def items(self) -> list[str]:
        """Menu labels; the algorithm entry shows the current choice."""
        algo = DISPLAY_NAMES[self.app.chase_algorithm]
        return ["Start game", f"Chase algorithm: {algo}", "Algorithm Lab", "Quit"]

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % 4
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % 4
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.activate(self.selected)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                if self.selected == ALGORITHM:
                    self.activate(ALGORITHM)
            elif event.key == pygame.K_l:
                self.activate(LAB)
            elif event.key == pygame.K_ESCAPE:
                self.app.quit()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self._item_rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    self.activate(index)

    def activate(self, index: int) -> None:
        """Run the action of a menu entry."""
        if index == START:
            from last_seen.ui.scenes.game_scene import GameScene

            self.app.push(GameScene(self.app))
        elif index == ALGORITHM:
            self.app.chase_algorithm = "greedy" if self.app.chase_algorithm == "astar" else "astar"
        elif index == LAB:
            self.open_lab()
        elif index == QUIT:
            self.app.quit()

    def open_lab(self) -> None:
        """Open the Algorithm Lab on the same map."""
        from last_seen.ui.scenes.lab_scene import LabScene

        self.app.push(LabScene(self.app))

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        colors = self.app.cfg.COLORS
        surface.fill(colors["background"])
        cx = surface.get_width() // 2
        draw_text(surface, "LAST SEEN", (cx, 140), 110, colors["panel_accent"], center=True)
        draw_text(
            surface,
            "a turn-based stealth game  -  SENG 465",
            (cx, 210),
            32,
            colors["panel_dim"],
            center=True,
        )
        self._item_rects = []
        for index, label in enumerate(self.items()):
            selected = index == self.selected
            color = colors["panel_accent"] if selected else colors["panel_text"]
            text = f"> {label} <" if selected else label
            self._item_rects.append(
                draw_text(surface, text, (cx, 320 + index * 60), 44, color, center=True)
            )
        hint = (
            "Up/Down: choose   Enter: select   Left/Right: change algorithm"
            "   F11: fullscreen   Esc: quit"
        )
        draw_text(
            surface, hint, (cx, surface.get_height() - 60), 26, colors["panel_dim"], center=True
        )
        draw_text(
            surface,
            "Steal the treasure from the vault and reach the exit unseen.",
            (cx, surface.get_height() - 100),
            28,
            colors["panel_text"],
            center=True,
        )
