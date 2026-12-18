"""The info panel on the right (section 3.15).

panel_rows() builds the content as plain data, so tests can check the text without a
window; draw_panel() only renders those rows. Guard details appear only in debug mode,
otherwise the panel would defeat the fog.
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from last_seen.core.game import GameState
from last_seen.core.search import DISPLAY_NAMES
from last_seen.ui.board import guard_color
from last_seen.ui.overlays import order_color
from last_seen.ui.text import draw_text

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Row:
    """One panel line: text, colour, size, and an optional colour swatch (legend)."""

    text: str
    color: RGB
    size: int = 22
    swatch: RGB | None = None
    gap: int = 0  # extra space above the line


def panel_lines(state: GameState, *, debug: bool, elapsed_s: float = 0.0) -> list[str]:
    """The panel's text, line by line."""
    return [row.text for row in panel_rows(state, debug=debug, elapsed_s=elapsed_s)]


def panel_rows(state: GameState, *, debug: bool, elapsed_s: float = 0.0) -> list[Row]:
    """Everything the panel shows, in order."""
    c = state.cfg.COLORS
    text, dim, accent = c["panel_text"], c["panel_dim"], c["panel_accent"]
    minutes, seconds = divmod(int(elapsed_s), 60)
    alarm = "off"
    if state.alarm_active:
        alarm = "ON  (" + (", ".join(state.alarm_responders) or "nobody") + " respond)"
    rows = [
        Row("LAST SEEN", accent, 40),
        Row(f"Turn {state.turn}    Time {minutes:02d}:{seconds:02d}", text, 24, gap=4),
        Row(f"Treasure: {'yes' if state.player.has_treasure else 'no'}", text, 24),
        Row(f"Alarm: {alarm}", c["lose"] if state.alarm_active else text, 24),
        Row(f"Chase algorithm: {DISPLAY_NAMES[state.chase_algorithm]}", text, 24),
        Row("Events", accent, 24, gap=8),
    ]
    rows += [Row(event, dim, 20) for event in state.log[-5:]] or [Row("-", dim, 20)]
    if debug:
        rows += _debug_rows(state)
    rows += [
        Row("Controls", accent, 24, gap=8),
        Row("Arrows/WASD move   Space wait", dim, 20),
        Row("Tab debug   G chase algorithm   L lab", dim, 20),
        Row("R restart   Esc menu   F11 fullscreen", dim, 20),
    ]
    return rows


def _debug_rows(state: GameState) -> list[Row]:
    """Guard table, belief counts and the colour legend."""
    c = state.cfg.COLORS
    rows = [Row("Guards  (* = alarm responder)", c["panel_accent"], 24, gap=8)]
    for g in state.guards:
        star = "*" if g.responding else ""
        target = f"({g.target[0]},{g.target[1]})" if g.target else "-"
        search = g.last_search
        work = (
            f"{DISPLAY_NAMES[search.algorithm]} {search.nodes_expanded}"
            if search
            else "no search, 0"
        )
        line = f"{g.id} ({g.pos[0]},{g.pos[1]}) {g.state.value}{star} -> {target}  {work} nodes"
        rows.append(Row(line, guard_color(state, g.id), 20))
    belief = state.knowledge.belief
    if belief is None:
        rows.append(Row("Belief: none (player seen or not hunted)", c["panel_dim"], 20, gap=4))
    else:
        counts = f"|b| = {len(belief)}   +{len(belief.last_added)} / -{len(belief.last_removed)}"
        rows.append(Row(f"Belief {counts}", c["belief"], 22, gap=4))
    rows.append(Row("Legend", c["panel_accent"], 24, gap=8))
    rows += [
        Row("guard vision", c["panel_dim"], 20, swatch=c["guard_cone"]),
        Row("camera vision", c["panel_dim"], 20, swatch=c["camera_cone"]),
        Row("expanded early (light) -> late (dark)", c["panel_dim"], 20, swatch=order_color(0, 2)),
        Row("belief: where the player may be", c["panel_dim"], 20, swatch=c["belief"]),
        Row("dot: added by PREDICT this turn", c["panel_dim"], 20, swatch=c["belief_added"]),
        Row("cross: removed by UPDATE", c["panel_dim"], 20, swatch=c["belief_removed"]),
        Row("line/box: guard path and target", c["panel_dim"], 20, swatch=(230, 230, 230)),
    ]
    return rows


def draw_panel(
    surface: pygame.Surface, rect: pygame.Rect, state: GameState, *, debug: bool, elapsed_s: float
) -> None:
    """Render the game's panel inside rect."""
    rows = panel_rows(state, debug=debug, elapsed_s=elapsed_s)
    draw_rows(surface, rect, rows, state.cfg.COLORS["panel_bg"])


def draw_rows(surface: pygame.Surface, rect: pygame.Rect, rows: list[Row], background: RGB) -> None:
    """Draw panel rows top to bottom; a swatch is a small colour box before the text."""
    surface.fill(background, rect)
    x = rect.x + 14
    y = rect.y + 12
    for row in rows:
        y += row.gap
        tx = x
        if row.swatch is not None:
            pygame.draw.rect(surface, row.swatch, pygame.Rect(x, y + 2, 14, 12))
            tx += 22
        draw_text(surface, row.text, (tx, y), row.size, row.color)
        y += row.size - 2
