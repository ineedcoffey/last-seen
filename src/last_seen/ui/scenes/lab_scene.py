"""Algorithm Lab scene (section 3.17): step through A*, Greedy and BFS, or play with a belief.

All logic lives in core.lab.LabSession; this scene turns input into LabSession calls and
draws its state.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from last_seen.core.lab import LabSession
from last_seen.core.search import DISPLAY_NAMES
from last_seen.ui.board import static_layer, tile_center, tile_rect
from last_seen.ui.overlays import order_color
from last_seen.ui.panel import Row, draw_rows
from last_seen.ui.text import draw_text

if TYPE_CHECKING:
    from last_seen.ui.app import App

_ALGO_KEYS = {pygame.K_1: "astar", pygame.K_2: "greedy", pygame.K_3: "bfs"}


class LabScene:
    """Search mode by default; B toggles belief mode."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.lab = LabSession(app.level.grid, app.cfg)
        self.lab.set_start(app.level.start)
        self.lab.set_goal(app.level.treasure)
        self.belief_mode = False
        self.show_numbers = False
        self.message = ""

    # ----------------------------------------------------------------- input

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            self._click(event)
        elif event.type == pygame.KEYDOWN:
            self._key(event.key)

    def _click(self, event: pygame.event.Event) -> None:
        ts = self.app.cfg.TILE_SIZE
        p = (event.pos[0] // ts, event.pos[1] // ts)
        if not self.app.level.grid.in_bounds(p):
            return
        ctrl = (
            bool(pygame.key.get_mods() & pygame.KMOD_CTRL) if pygame.display.get_init() else False
        )
        secondary = event.button == 3 or ctrl
        if self.belief_mode:
            if secondary:
                self.lab.place_observer(p)
            else:
                self.lab.belief_reset(p)
        elif secondary:
            self.lab.set_goal(p)
        else:
            self.lab.set_start(p)

    def _key(self, key: int) -> None:
        lab = self.lab
        if key == pygame.K_ESCAPE:
            self.app.pop()
        elif key == pygame.K_b:
            self.belief_mode = not self.belief_mode
        elif self.belief_mode:
            if key == pygame.K_f:
                lab.rotate_observer()
            elif key == pygame.K_p:
                lab.belief_predict()
                self.message = "PREDICT: added every walkable neighbour"
            elif key == pygame.K_u:
                removed = lab.belief_update()
                self.message = f"UPDATE: removed {removed} tile(s) the observer sees"
        elif key in _ALGO_KEYS:
            lab.set_algorithm(_ALGO_KEYS[key])
        elif key == pygame.K_SPACE:
            lab.step()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            lab.run_all()
        elif key == pygame.K_r:
            lab.reset()
        elif key == pygame.K_n:
            self.show_numbers = not self.show_numbers

    def update(self, dt: float) -> None:
        pass

    # ----------------------------------------------------------------- drawing

    def draw(self, surface: pygame.Surface) -> None:
        cfg = self.app.cfg
        surface.fill(cfg.COLORS["background"])
        surface.blit(static_layer(self.app.level.grid, cfg, self.app.sprites), (0, 0))
        layer = pygame.Surface(self.app.board_size, pygame.SRCALPHA)
        if self.belief_mode:
            self._draw_belief(layer)
            surface.blit(layer, (0, 0))
            self._draw_observer(surface)
        else:
            self._draw_search(layer)
            surface.blit(layer, (0, 0))
            self._draw_search_lines(surface)
        self._draw_panel(surface)

    def _draw_search(self, layer: pygame.Surface) -> None:
        ts = self.app.cfg.TILE_SIZE
        colors = self.app.cfg.COLORS
        total = len(self.lab.explored)
        for i, p in enumerate(self.lab.explored):
            layer.fill((*order_color(i, total), 200), tile_rect(p, ts))
        for p in self.lab.frontier:
            layer.fill((*colors["frontier"], 150), tile_rect(p, ts))

    def _draw_search_lines(self, surface: pygame.Surface) -> None:
        ts = self.app.cfg.TILE_SIZE
        lab = self.lab
        if self.show_numbers:
            for i, p in enumerate(lab.explored):
                draw_text(surface, str(i + 1), tile_center(p, ts), 16, (20, 20, 20), center=True)
        if lab.current is not None:
            pygame.draw.rect(surface, (20, 20, 20), tile_rect(lab.current.expanded, ts), 3)
        if lab.result is not None and lab.result.path is not None and len(lab.result.path) > 1:
            points = [tile_center(p, ts) for p in lab.result.path]
            pygame.draw.lines(surface, self.app.cfg.COLORS["path"], False, points, 4)
        for p, label, color in ((lab.start, "S", (40, 120, 230)), (lab.goal, "G", (200, 40, 40))):
            if p is not None:
                pygame.draw.circle(surface, color, tile_center(p, ts), ts // 2 - 2)
                draw_text(surface, label, tile_center(p, ts), 24, (255, 255, 255), center=True)

    def _draw_belief(self, layer: pygame.Surface) -> None:
        ts = self.app.cfg.TILE_SIZE
        colors = self.app.cfg.COLORS
        for p in self.lab.observer_view():
            if not self.app.level.grid.is_wall(p):
                layer.fill((*colors["guard_cone"], 60), tile_rect(p, ts))
        belief = self.lab.belief
        if belief is None:
            return
        for p in belief.tiles:
            layer.fill((*colors["belief"], 110), tile_rect(p, ts))
            pygame.draw.rect(layer, (*colors["belief"], 230), tile_rect(p, ts), 2)
        for p in belief.last_added:
            pygame.draw.circle(layer, (*colors["belief_added"], 255), tile_center(p, ts), 5)
        for p in belief.last_removed:
            r = tile_rect(p, ts).inflate(-10, -10)
            pygame.draw.line(layer, (*colors["belief_removed"], 255), r.topleft, r.bottomright, 3)
            pygame.draw.line(layer, (*colors["belief_removed"], 255), r.topright, r.bottomleft, 3)

    def _draw_observer(self, surface: pygame.Surface) -> None:
        lab = self.lab
        if lab.observer is None:
            return
        ts = self.app.cfg.TILE_SIZE
        center = tile_center(lab.observer, ts)
        pygame.draw.circle(surface, (60, 60, 75), center, ts // 2 - 3)
        pygame.draw.circle(surface, self.app.cfg.COLORS["guard_cone"], center, ts // 2 - 1, 2)
        dx, dy = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}[lab.observer_facing]
        nose = (center[0] + dx * (ts // 2 - 3), center[1] + dy * (ts // 2 - 3))
        pygame.draw.line(surface, (250, 250, 250), center, nose, 3)

    def _panel_rows(self) -> list[Row]:
        c = self.app.cfg.COLORS
        text, dim, accent = c["panel_text"], c["panel_dim"], c["panel_accent"]
        rows = [Row("ALGORITHM LAB", accent, 40)]
        if self.belief_mode:
            return rows + self._belief_rows(text, dim, accent)
        lab = self.lab
        rows += [
            Row(f"Algorithm: {DISPLAY_NAMES[lab.algorithm]}", text, 26, gap=4),
            Row(f"Steps: {lab.steps}", text, 24),
            Row(f"Frontier size: {len(lab.frontier)}", text, 24, swatch=c["frontier"]),
            Row(f"Nodes expanded: {len(lab.explored)}", text, 24, swatch=order_color(0, 2)),
        ]
        ev = lab.current
        if ev is not None:
            rows.append(Row(f"Current node: ({ev.expanded[0]},{ev.expanded[1]})", text, 24, gap=6))
            if lab.algorithm == "astar":
                rows.append(Row(f"g = {ev.g}   h = {ev.h}   f = g + h = {ev.g + ev.h}", text, 24))
            elif lab.algorithm == "greedy":
                rows.append(Row(f"h = {ev.h}   (f = h, cost so far ignored)", text, 24))
            else:
                rows.append(Row(f"depth = {ev.g}", text, 24))
        if lab.result is not None:
            cost = lab.result.cost if lab.result.found else "no path"
            rows += [
                Row("Finished", accent, 24, gap=6),
                Row(f"Path cost: {cost}", text, 24),
                Row(f"Time: {lab.result.time_ms:.3f} ms", text, 24),
            ]
        rows += [
            Row("Controls", accent, 24, gap=10),
            Row("Left click: start   Right click: goal", dim, 20),
            Row("1 A*   2 Greedy   3 BFS", dim, 20),
            Row("Space: one expansion   Enter: run to end", dim, 20),
            Row("R reset   N numbers   B belief mode", dim, 20),
            Row("Esc back", dim, 20),
            Row("Legend", accent, 24, gap=10),
            Row("explored: light = early, dark = late", dim, 20, swatch=order_color(0, 2)),
            Row("frontier (waiting to be expanded)", dim, 20, swatch=c["frontier"]),
            Row("outline: node expanded last step", dim, 20, swatch=(20, 20, 20)),
            Row("line: final path", dim, 20, swatch=c["path"]),
        ]
        return rows

    def _belief_rows(self, text: tuple, dim: tuple, accent: tuple) -> list[Row]:
        c = self.app.cfg.COLORS
        lab = self.lab
        rows = [Row("Belief mode", text, 26, gap=4)]
        if lab.belief is None:
            rows.append(Row("Left click a tile: last seen here", dim, 22))
        else:
            b = lab.belief
            rows += [
                Row(f"|b| = {len(b)}", text, 24, swatch=c["belief"]),
                Row(f"added: {len(b.last_added)}", text, 24, swatch=c["belief_added"]),
                Row(f"removed: {len(b.last_removed)}", text, 24, swatch=c["belief_removed"]),
            ]
        facing = lab.observer_facing if lab.observer else "-"
        rows.append(Row(f"Observer facing: {facing}", text, 24))
        if self.message:
            rows.append(Row(self.message, accent, 20, gap=4))
        rows += [
            Row("Controls", accent, 24, gap=10),
            Row("Left click: last-seen tile, b = {tile}", dim, 20),
            Row("Right click: place observer   F: rotate", dim, 20),
            Row("P: PREDICT   U: UPDATE", dim, 20),
            Row("B search mode   Esc back", dim, 20),
            Row("Source: SearchInComplexEnvs.pdf", dim, 20, gap=10),
            Row("slides 43, 56-60 (belief states)", dim, 20),
        ]
        return rows

    def _draw_panel(self, surface: pygame.Surface) -> None:
        w, h = self.app.board_size
        rect = pygame.Rect(w, 0, surface.get_width() - w, h)
        draw_rows(surface, rect, self._panel_rows(), self.app.cfg.COLORS["panel_bg"])
