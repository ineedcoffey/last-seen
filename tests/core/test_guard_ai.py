from last_seen.core.actors import Guard
from last_seen.core.belief import BeliefState
from last_seen.core.grid import Grid, guard_neighbors
from last_seen.core.guard_ai import choose_search_target, next_patrol_tile, plan_path

ROOM = Grid(["#########"] + ["#.......#"] * 5 + ["#########"])


def guard_at(pos, loop=None) -> Guard:
    return Guard("g1", pos, "E", loop or (pos,))


def belief_of(*tiles) -> BeliefState:
    b = BeliefState(tiles[0])
    for t in tiles[1:]:
        b._tiles.add(t)  # test-only shortcut to build an arbitrary belief
    return b


def test_search_target_is_nearest_belief_tile():
    b = belief_of((7, 5), (3, 1))
    target, result = choose_search_target(guard_at((1, 1)), b, set(), guard_neighbors(ROOM))
    assert target == (3, 1)
    assert result.algorithm == "bfs"


def test_search_target_avoids_reserved():
    b = belief_of((7, 5), (3, 1))
    target, _ = choose_search_target(guard_at((1, 1)), b, {(3, 1)}, guard_neighbors(ROOM))
    assert target == (7, 5)


def test_search_target_shares_when_all_reserved():
    b = belief_of((3, 1))
    target, _ = choose_search_target(guard_at((1, 1)), b, {(3, 1)}, guard_neighbors(ROOM))
    assert target == (3, 1)


def test_search_target_none_when_belief_only_behind_hide():
    grid = Grid(["#######", "#..H..#", "#######"])
    b = belief_of((4, 1), (5, 1))
    target, result = choose_search_target(guard_at((1, 1)), b, set(), guard_neighbors(grid))
    assert target is None and not result.found


def test_plan_path_uses_named_algorithm():
    nb = guard_neighbors(ROOM)
    assert plan_path("greedy", nb, (1, 1), (5, 4)).algorithm == "greedy"
    result = plan_path("astar", nb, (1, 1), (5, 4))
    assert result.algorithm == "astar" and result.cost == 7


def test_next_patrol_tile_cycles():
    g = guard_at((1, 1), loop=((1, 1), (2, 1), (3, 1)))
    assert next_patrol_tile(g) == (2, 1)
    g.loop_index = 2
    assert next_patrol_tile(g) == (1, 1)
