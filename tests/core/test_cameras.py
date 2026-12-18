from last_seen.config import DEFAULT
from last_seen.core.actors import Camera, Guard, GuardState
from last_seen.core.cameras import aim_at, camera_view, sweep
from last_seen.core.grid import Grid
from last_seen.core.mapfile import CameraSpec, GuardSpec

ROOM = Grid(["###########"] + ["#.........#"] * 8 + ["###########"])


def make_cam(wall=(5, 0), facing="S", lo=-30, hi=30, step=15, fov=None) -> Camera:
    return Camera.from_spec(CameraSpec("c1", wall, facing, lo, hi, step, fov), DEFAULT)


def test_eye_and_base_angle():
    cam = make_cam()
    assert cam.eye == (5, 1)
    assert cam.offset == -30 and cam.direction == 1 and not cam.tracking
    assert cam.angle == 60
    assert cam.fov == DEFAULT.CAMERA_FOV_DEG
    assert make_cam(fov=40).fov == 40


def test_sweep_bounces():
    cam = make_cam()
    offsets = []
    for _ in range(6):
        sweep(cam)
        offsets.append(cam.offset)
    assert offsets == [-15, 0, 15, 30, 15, 0]


def test_sweep_clamps_when_step_overshoots():
    cam = make_cam(lo=-20, hi=20, step=15)
    offsets = []
    for _ in range(4):
        sweep(cam)
        offsets.append(cam.offset)
    assert offsets == [-5, 10, 20, 5]


def test_aim_clamps_to_limits():
    cam = make_cam(lo=-30, hi=30)  # eye (5,1) facing S (90)
    aim_at(cam, (5, 6))
    assert cam.offset == 0
    aim_at(cam, (9, 1))  # straight east = -90 relative to south
    assert cam.offset == -30
    aim_at(cam, (1, 2))  # nearly west
    assert cam.offset == 30


def test_aim_wraps_for_north_facing():
    cam = Camera.from_spec(CameraSpec("c2", (5, 6), "N", -45, 45, 15, None), DEFAULT)
    assert cam.eye == (5, 5)
    aim_at(cam, (8, 2))
    assert cam.offset == 45
    aim_at(cam, (2, 2))
    assert cam.offset == -45
    aim_at(cam, (5, 1))
    assert cam.offset == 0


def test_camera_view_respects_los_range_cone():
    grid = Grid(
        [
            "###########",
            "#.........#",
            "#.........#",
            "#....#....#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#.........#",
            "###########",
        ]
    )
    cam = make_cam(lo=0, hi=0)  # eye (5,1) looking straight south
    view = camera_view(cam, grid, DEFAULT)
    assert (5, 1) in view and (5, 2) in view
    assert (5, 3) in view  # the wall itself
    assert (5, 4) not in view  # behind the wall
    assert (3, 6) in view  # inside the cone and range; the line passes beside the wall
    assert (1, 2) not in view  # outside the 60 degree cone
    assert (5, 8) not in view  # behind the wall and out of range


def test_guard_from_spec():
    g = Guard.from_spec(GuardSpec("g1", ((2, 2), (6, 2))), ROOM)
    assert g.pos == (2, 2) and g.facing == "E"
    assert g.state is GuardState.PATROL
    assert g.loop[0] == (2, 2) and len(g.loop) == 8
    still = Guard.from_spec(GuardSpec("g2", ((3, 3),)), ROOM)
    assert still.facing == "S" and still.loop == ((3, 3),)
