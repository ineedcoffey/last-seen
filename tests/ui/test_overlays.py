import pygame
import pytest

from last_seen.config import MAIN_MAP
from last_seen.core.belief import BeliefState
from last_seen.core.game import Action, GameState
from last_seen.core.mapfile import load_level
from last_seen.ui.overlays import draw_debug, order_color
from last_seen.ui.panel import draw_panel, panel_lines


@pytest.fixture
def state():
    return GameState(load_level(MAIN_MAP))


@pytest.mark.parametrize("total", [2, 10, 100])
def test_order_color_gets_darker(total):
    sums = [sum(order_color(i, total)) for i in range(total)]
    assert all(a > b for a, b in zip(sums, sums[1:], strict=False))


def test_order_color_single_tile():
    assert len(order_color(0, 1)) == 3


def test_panel_always_shows_basics(state):
    state.step(Action.RIGHT)
    text = "\n".join(panel_lines(state, debug=False, elapsed_s=83))
    assert "Turn 1" in text and "01:23" in text
    assert "Treasure: no" in text and "Alarm: off" in text and "A*" in text


def test_panel_hides_guard_rows_without_debug(state):
    lines = panel_lines(state, debug=False)
    assert not any(line.startswith("g1 ") for line in lines)
    assert not any("|b|" in line for line in lines)


def test_panel_shows_guard_rows_in_debug(state):
    state.step(Action.WAIT)
    rows = [line for line in panel_lines(state, debug=True) if line.startswith("g1 ")]
    assert len(rows) == 1
    assert "PATROL" in rows[0] and "nodes" in rows[0]


def test_panel_shows_belief_counts(state):
    belief = BeliefState(state.player.pos)
    belief.predict(state.grid)
    state.knowledge.belief = belief
    text = "\n".join(panel_lines(state, debug=True))
    assert "|b| = 3" in text and "+2" in text and "-0" in text


def test_panel_lists_last_events(state):
    state.step(Action.RIGHT)
    state.log.extend(f"t1: event {i}" for i in range(8))
    lines = panel_lines(state, debug=False)
    assert "t1: event 7" in lines and "t1: event 3" in lines and "t1: event 2" not in lines


def test_debug_draw_runs(state):
    pygame.init()
    for action in (Action.RIGHT, Action.RIGHT, Action.WAIT):
        state.step(action)
    surface = pygame.Surface((1440, 700))
    draw_debug(surface, state)
    draw_panel(surface, pygame.Rect(1120, 0, 320, 700), state, debug=True, elapsed_s=5.0)
    draw_panel(surface, pygame.Rect(1120, 0, 320, 700), state, debug=False, elapsed_s=5.0)
