from last_seen.core.grid import (
    Grid,
    Tile,
    direction_name,
    euclid,
    guard_neighbors,
    manhattan,
    player_neighbors,
)

OPEN_5X5 = ["#######", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#", "#######"]


def test_dimensions():
    g = Grid(["#####", "#.H.#", "#####"])
    assert (g.width, g.height) == (5, 3)
    assert g.tile((2, 1)) is Tile.HIDE


def test_out_of_bounds_is_wall():
    g = Grid(["#####", "#...#", "#####"])
    assert g.is_wall((-1, 0))
    assert g.is_wall((5, 1))
    assert not g.in_bounds((0, 3))
    assert not g.walkable((10, 10))


def test_neighbors_order():
    g = Grid(OPEN_5X5)
    assert g.neighbors((2, 2)) == [(2, 1), (3, 2), (2, 3), (1, 2)]
    assert g.neighbors((3, 3)) == [(3, 2), (4, 3), (3, 4), (2, 3)]
    assert g.neighbors((1, 1)) == [(2, 1), (1, 2)]


def test_guard_neighbors_skip_hide_unless_allowed():
    g = Grid(["#####", "#.H.#", "#####"])
    assert player_neighbors(g)((1, 1)) == [(2, 1)]
    assert list(guard_neighbors(g)((1, 1))) == []
    assert list(guard_neighbors(g, frozenset({(2, 1)}))((1, 1))) == [(2, 1)]


def test_manhattan_and_euclid():
    assert manhattan((0, 0), (3, 4)) == 7
    assert euclid((0, 0), (3, 4)) == 5.0


def test_direction_name():
    assert direction_name((1, 1), (1, 0)) == "N"
    assert direction_name((1, 1), (2, 1)) == "E"
    assert direction_name((1, 1), (1, 2)) == "S"
    assert direction_name((1, 1), (0, 1)) == "W"


def test_positions_and_walkable_positions():
    g = Grid(["#####", "#PH$#", "#####"])
    assert g.positions(Tile.START) == [(1, 1)]
    assert g.walkable_positions() == [(1, 1), (2, 1), (3, 1)]
