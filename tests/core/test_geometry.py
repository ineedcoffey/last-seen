from last_seen.core.geometry import (
    angle_to,
    has_line_of_sight,
    in_cone,
    line_cells,
    signed_angle_diff,
)
from last_seen.core.grid import Grid

WALLED = Grid(["#######", "#.....#", "#..#..#", "#.....#", "#######"])


def test_line_cells_endpoints():
    cells = line_cells((0, 0), (3, 1))
    assert cells[0] == (0, 0)
    assert cells[-1] == (3, 1)
    assert len(cells) == 4


def test_line_cells_is_connected_and_works_backwards():
    cells = line_cells((5, 4), (0, 0))
    assert cells[0] == (5, 4) and cells[-1] == (0, 0)
    for a, b in zip(cells, cells[1:], strict=False):
        assert max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1


def test_los_blocked_by_wall():
    assert not has_line_of_sight(WALLED, (1, 2), (5, 2))
    assert has_line_of_sight(WALLED, (1, 1), (5, 1))


def test_los_adjacent_true():
    assert has_line_of_sight(WALLED, (2, 2), (3, 2))  # a wall target itself can be seen


def test_angle_to_cardinals():
    assert angle_to((0, 0), (1, 0)) == 0
    assert angle_to((0, 0), (0, 1)) == 90
    assert angle_to((0, 0), (-1, 0)) == 180
    assert angle_to((0, 0), (0, -1)) == 270


def test_signed_angle_diff_wraps():
    assert signed_angle_diff(350, 10) == 20
    assert signed_angle_diff(10, 350) == -20
    assert signed_angle_diff(0, 180) == 180


def test_cone_edges():
    assert in_cone((0, 0), 0, 90, 5, (1, 1))
    assert not in_cone((0, 0), 0, 90, 5, (1, 2))
    assert in_cone((0, 0), 0, 90, 5, (0, 0))


def test_range_is_euclidean():
    assert in_cone((0, 0), 45, 90, 5, (3, 4))
    assert not in_cone((0, 0), 45, 90, 5, (4, 4))
