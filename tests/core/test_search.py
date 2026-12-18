import random

import pytest
from conftest import test_map

from last_seen.core.grid import Grid, guard_neighbors, player_neighbors
from last_seen.core.search import (
    DISPLAY_NAMES,
    SEARCHES,
    STEPPERS,
    astar,
    bfs,
    greedy,
    route_loop,
)

ALGOS = ["astar", "greedy", "bfs"]
EMPTY_20X12 = Grid(["#" * 20] + ["#" + "." * 18 + "#"] * 10 + ["#" * 20])


def assert_valid_path(grid, result, start, goal):
    path = result.path
    assert path[0] == start and path[-1] == goal
    assert result.cost == len(path) - 1
    for a, b in zip(path, path[1:], strict=False):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
        assert grid.walkable(b)


def test_astar_cost_and_valid_path():
    level = test_map("open_20x12.txt")
    nb = player_neighbors(level.grid)
    start, goal = (10, 4), (10, 8)  # the inner wall lies between them
    result = astar(nb, start, goal)
    assert result.algorithm == "astar"
    assert result.cost == bfs(nb, start, goal).cost
    assert result.cost > 4  # it had to walk around the wall
    assert_valid_path(level.grid, result, start, goal)


def test_astar_matches_bfs_cost_on_many_pairs():
    level = test_map("open_20x12.txt")
    nb = player_neighbors(level.grid)
    tiles = level.grid.walkable_positions()
    rng = random.Random(465)
    for _ in range(50):
        s, g = rng.choice(tiles), rng.choice(tiles)
        a, b = astar(nb, s, g), bfs(nb, s, g)
        assert a.cost == b.cost
        assert_valid_path(level.grid, a, s, g)


def test_greedy_is_suboptimal_on_trap():
    level = test_map("greedy_trap.txt")
    nb = player_neighbors(level.grid)
    g = greedy(nb, level.start, level.treasure)
    a = astar(nb, level.start, level.treasure)
    assert g.found and a.found
    assert g.cost > a.cost
    assert_valid_path(level.grid, g, level.start, level.treasure)


def test_astar_expands_fewer_than_bfs_in_open_room():
    nb = player_neighbors(EMPTY_20X12)
    a = astar(nb, (1, 1), (18, 10))
    b = bfs(nb, (1, 1), (18, 10))
    assert a.cost == b.cost == 26
    assert a.nodes_expanded < b.nodes_expanded


@pytest.mark.parametrize("name", ALGOS)
def test_start_equals_goal(name):
    result = SEARCHES[name](player_neighbors(EMPTY_20X12), (3, 3), (3, 3))
    assert result.path == ((3, 3),)
    assert result.cost == 0
    assert result.expanded == ()


@pytest.mark.parametrize("name", ALGOS)
def test_unreachable(name):
    grid = Grid(["#######", "#..#..#", "#######"])
    result = SEARCHES[name](player_neighbors(grid), (1, 1), (5, 1))
    assert result.path is None and result.cost is None
    assert not result.found
    assert set(result.expanded) == {(1, 1), (2, 1)}


def test_bfs_predicate_goal_finds_nearest():
    result = bfs(player_neighbors(EMPTY_20X12), (1, 1), lambda p: p in {(8, 8), (3, 1)})
    assert result.path[-1] == (3, 1)
    assert result.cost == 2


def test_bfs_respects_guard_neighbors():
    grid = Grid(["#######", "#..H..#", "#######"])
    assert not bfs(guard_neighbors(grid), (1, 1), (5, 1)).found
    assert bfs(player_neighbors(grid), (1, 1), (5, 1)).cost == 4


@pytest.mark.parametrize("name", ALGOS)
def test_stepper_and_function_agree(name):
    level = test_map("open_20x12.txt")
    nb = player_neighbors(level.grid)
    gen = STEPPERS[name](nb, level.start, level.treasure)
    events = []
    try:
        while True:
            events.append(next(gen))
    except StopIteration as stop:
        stepped = stop.value
    result = SEARCHES[name](nb, level.start, level.treasure)
    assert [e.expanded for e in events] == list(result.expanded)
    assert stepped.path == result.path


@pytest.mark.parametrize("name", ALGOS)
def test_deterministic(name):
    level = test_map("open_20x12.txt")
    nb = player_neighbors(level.grid)
    first = SEARCHES[name](nb, level.start, level.treasure)
    second = SEARCHES[name](nb, level.start, level.treasure)
    assert first.expanded == second.expanded
    assert first.time_ms >= 0


def test_display_names():
    assert DISPLAY_NAMES == {"astar": "A*", "greedy": "Greedy Best-First", "bfs": "BFS"}


def test_route_loop_returns_to_first_waypoint():
    nb = player_neighbors(EMPTY_20X12)
    loop = route_loop(nb, [(2, 2), (5, 2), (5, 4)])
    assert loop[0] == (2, 2)
    assert (5, 2) in loop and (5, 4) in loop
    cycle = list(loop) + [loop[0]]
    for a, b in zip(cycle, cycle[1:], strict=False):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


def test_route_loop_single_waypoint_stands_still():
    assert route_loop(player_neighbors(EMPTY_20X12), [(4, 4)]) == ((4, 4),)


def test_route_loop_raises_without_path():
    grid = Grid(["#######", "#..#..#", "#######"])
    with pytest.raises(ValueError):
        route_loop(player_neighbors(grid), [(1, 1), (5, 1)])
