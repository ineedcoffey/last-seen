import time

import pytest

from last_seen.config import DEFAULT, MAIN_MAP
from last_seen.core.game import Action, GameState, Status
from last_seen.core.grid import Tile, player_neighbors
from last_seen.core.mapfile import load_level
from last_seen.core.search import bfs
from last_seen.core.solver import naive_route_is_safe, shortest_route, solve


@pytest.fixture(scope="module")
def level():
    return load_level(MAIN_MAP)


@pytest.fixture(scope="module")
def solution(level):
    return solve(level, DEFAULT)


def test_main_map_shape_and_counts(level):
    assert (level.grid.width, level.grid.height) == (40, 25)
    assert 4 <= len(level.guards) <= 5
    assert 3 <= len(level.cameras) <= 4
    assert len(level.grid.positions(Tile.HIDE)) >= 6
    assert level.exit != level.start


def test_main_map_all_floor_reachable(level):
    reached = set(bfs(player_neighbors(level.grid), level.start, lambda _p: False).expanded)
    assert reached == set(level.grid.walkable_positions())


def test_main_map_hiding_spots_not_on_guard_loops(level):
    state = GameState(level)
    loop_tiles = {p for g in state.guards for p in g.loop}
    assert not loop_tiles & set(level.grid.positions(Tile.HIDE))


def test_main_map_is_solvable(solution):
    assert solution is not None


def test_main_map_needs_timing(level, solution):
    assert not naive_route_is_safe(level, DEFAULT)
    shortest = len(shortest_route(level)) - 1
    assert 1.5 * shortest <= solution.turns <= 3 * shortest


def test_main_map_solution_wins_in_real_game(level, solution):
    state = GameState(level, DEFAULT)
    for action in solution.actions:
        assert state.step(action)
        assert state.knowledge.last_seen is None
    assert state.status is Status.WON


def test_turn_is_fast(level):
    state = GameState(level, DEFAULT)
    t0 = time.perf_counter()
    for _ in range(100):
        state.step(Action.WAIT)
    assert (time.perf_counter() - t0) / 100 < 0.050
