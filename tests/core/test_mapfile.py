import pytest
from conftest import MAPS, level_from

from last_seen.core.grid import Tile
from last_seen.core.mapfile import MapFormatError, load_level


def test_parse_minimal_level():
    level = load_level(MAPS / "tiny.txt")
    assert level.name == "tiny"
    assert (level.grid.width, level.grid.height) == (9, 5)
    assert level.start == (1, 1)
    assert level.treasure == (6, 3)
    assert level.exit == (7, 1)
    assert len(level.guards) == 1
    assert level.guards[0].id == "g1"
    assert level.guards[0].route == ((1, 3), (5, 3))
    cam = level.cameras[0]
    assert (cam.id, cam.wall, cam.facing) == ("c1", (4, 0), "S")
    assert (cam.sweep_min, cam.sweep_max, cam.step, cam.fov) == (-30, 30, 15, None)
    assert cam.eye == (4, 1)


def test_missing_exit_means_start():
    level = level_from(
        """
        [grid]
        #####
        #P.$#
        #####
        """
    )
    assert level.exit == level.start == (1, 1)
    assert level.guards == () and level.cameras == ()


def test_comments_and_blank_lines():
    level = level_from(
        """
        ; header comment

        [grid]
        ; a comment inside the grid section
        #####
        #P.$#

        #####
        [cameras]
        c1 = wall:2,2 facing:N sweep:-10..10 step:5 fov:40   ; trailing comment
        """
    )
    assert level.grid.height == 3
    assert level.grid.tile((2, 1)) is Tile.FLOOR
    assert level.cameras[0].fov == 40
    assert level.cameras[0].eye == (2, 1)


GOOD_GRID = """[grid]
#######
#P..$.#
#.H...#
#######
"""


@pytest.mark.parametrize(
    "text",
    [
        "[grid]\n#####\n#P$#\n#####\n",  # non-rectangular row
        "[grid]\n#####\n#P.$.\n#####\n",  # border gap
        "[grid]\n######\n#PP.$#\n######\n",  # two P
        "[grid]\n######\n#P.$E#\n#E...#\n######\n",  # two E
        "[grid]\n#####\n#P..#\n#####\n",  # no treasure
        "[grid]\n#####\n#P.X#\n#####\n",  # unknown character
        GOOD_GRID + "[guards]\ng1 = 0,0 1,1\n",  # waypoint on wall
        GOOD_GRID + "[guards]\ng1 = 2,2 3,2\n",  # waypoint on H
        GOOD_GRID + "[cameras]\nc1 = wall:2,1 facing:S sweep:-30..30 step:15\n",  # wall not #
        GOOD_GRID + "[cameras]\nc1 = wall:0,1 facing:W sweep:-30..30 step:15\n",  # eye on wall
        GOOD_GRID + "[cameras]\nc1 = wall:3,0 facing:S sweep:-100..0 step:15\n",  # out of range
        GOOD_GRID + "[cameras]\nc1 = wall:3,0 facing:S sweep:30..-30 step:15\n",  # min > max
        GOOD_GRID + "[cameras]\nc1 = wall:3,0 facing:S sweep:-30..30 step:0\n",  # step 0
        GOOD_GRID + "[guards]\ng1 = 1,1\ng1 = 3,1\n",  # duplicate id
        GOOD_GRID + "[cameras]\nc1 = wall:3,0 facing:Q sweep:-30..30 step:15\n",  # bad facing
        GOOD_GRID + "[doors]\n",  # unknown section
    ],
)
def test_errors_have_line_numbers(text):
    with pytest.raises(MapFormatError, match="line"):
        level_from(text)


def test_error_points_to_the_right_line():
    with pytest.raises(MapFormatError, match="line 7"):
        level_from(GOOD_GRID + "[guards]\ng1 = 2,2 3,2\n")


def test_unconnected_waypoints_raise_map_error():
    text = "[grid]\n########\n#P.H.$.#\n########\n[guards]\ng1 = 1,1 5,1\n"
    with pytest.raises(MapFormatError, match="line 6"):
        level_from(text)
