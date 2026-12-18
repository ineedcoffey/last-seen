from last_seen.core.grid import Grid
from last_seen.core.vision import visible_tiles

OPEN = Grid(["#########"] + ["#.......#"] * 7 + ["#########"])


def test_visible_360_open_room():
    seen = visible_tiles(OPEN, (4, 4), None, 360, 2)
    assert len(seen) == 13


def test_cone_limits_visible_tiles():
    seen = visible_tiles(OPEN, (4, 4), 0, 90, 2)  # facing east
    assert (6, 4) in seen and (5, 5) in seen
    assert (3, 4) not in seen and (4, 6) not in seen


def test_wall_blocks_tiles_behind_it():
    g = Grid(["#######", "#.....#", "#..#..#", "#.....#", "#######"])
    seen = visible_tiles(g, (1, 2), 0, 90, 5)
    assert (3, 2) in seen  # the wall itself is visible
    assert (4, 2) not in seen and (5, 2) not in seen


def test_hiding_spots_do_not_block():
    g = Grid(["#######", "#..H..#", "#######"])
    assert (5, 1) in visible_tiles(g, (1, 1), 0, 90, 5)
