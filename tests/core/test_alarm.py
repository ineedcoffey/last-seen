from last_seen.core.alarm import nearest_guards
from last_seen.core.grid import Grid, guard_neighbors

# The alarm is at (1,1). g_air stands at (1,3): 2 tiles away by air but behind a wall,
# so on foot it is far. g_walk stands at (5,1): 4 tiles away along the open corridor.
WALLED = Grid(
    [
        "#########",
        "#.......#",
        "######..#",
        "#.......#",
        "#########",
    ]
)


def test_nearest_by_walking_not_air():
    nb = guard_neighbors(WALLED)
    order = nearest_guards(nb, (1, 1), {"g_air": (1, 3), "g_walk": (5, 1)}, 1)
    assert order == ["g_walk"]


def test_k_limits_result():
    nb = guard_neighbors(WALLED)
    guards = {"a": (2, 1), "b": (3, 1), "c": (4, 1)}
    assert nearest_guards(nb, (1, 1), guards, 2) == ["a", "b"]


def test_all_reachable_in_walking_order():
    nb = guard_neighbors(WALLED)
    order = nearest_guards(nb, (1, 1), {"g_air": (1, 3), "g_walk": (5, 1)}, 5)
    assert order == ["g_walk", "g_air"]


def test_unreachable_guard_skipped():
    grid = Grid(["#######", "#..#..#", "#######"])
    order = nearest_guards(guard_neighbors(grid), (1, 1), {"g1": (2, 1), "g2": (5, 1)}, 2)
    assert order == ["g1"]


def test_ties_by_id():
    grid = Grid(["#######", "#.....#", "#######"])
    order = nearest_guards(guard_neighbors(grid), (3, 1), {"g2": (4, 1), "g1": (2, 1)}, 2)
    assert order == ["g1", "g2"]


def test_guard_on_alarm_tile_comes_first():
    grid = Grid(["#######", "#.....#", "#######"])
    order = nearest_guards(guard_neighbors(grid), (3, 1), {"g1": (2, 1), "g9": (3, 1)}, 1)
    assert order == ["g9"]
