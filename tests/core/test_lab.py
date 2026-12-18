import pytest

from last_seen.config import MAIN_MAP
from last_seen.core.grid import player_neighbors
from last_seen.core.lab import LabSession
from last_seen.core.mapfile import load_level
from last_seen.core.search import STEPPERS, run

GRID = load_level(MAIN_MAP).grid
START, GOAL = (1, 12), (26, 6)


def session(algorithm="astar") -> LabSession:
    lab = LabSession(GRID)
    lab.set_algorithm(algorithm)
    lab.set_start(START)
    lab.set_goal(GOAL)
    return lab


@pytest.mark.parametrize("name", ["astar", "greedy", "bfs"])
def test_stepping_to_end_equals_run(name):
    lab = session(name)
    while lab.result is None:
        assert lab.step()
    expected = run(STEPPERS[name](player_neighbors(GRID), START, GOAL))
    assert lab.explored == list(expected.expanded)
    assert lab.result.path == expected.path
    assert lab.steps == len(expected.expanded)
    assert not lab.step()  # finished: nothing more to do


def test_run_all_finishes_with_time():
    lab = session("bfs")
    lab.run_all()
    assert lab.result is not None and lab.result.found and lab.result.time_ms > 0


def test_current_event_has_scores():
    lab = session("astar")
    lab.step()
    lab.step()
    ev = lab.current
    assert ev is not None and ev.g is not None and ev.h is not None


def test_changing_algorithm_resets():
    lab = session("astar")
    for _ in range(5):
        lab.step()
    lab.set_algorithm("greedy")
    assert lab.algorithm == "greedy"
    assert lab.explored == [] and lab.steps == 0 and lab.result is None
    assert lab.frontier == {START}


@pytest.mark.parametrize("name", ["astar", "greedy", "bfs"])
def test_frontier_never_contains_explored(name):
    lab = session(name)
    while lab.step():
        assert lab.frontier.isdisjoint(lab.explored)


def test_step_without_goal_does_nothing():
    lab = LabSession(GRID)
    lab.set_start(START)
    assert not lab.step()


def test_wall_clicks_are_ignored():
    lab = session()
    lab.set_start((0, 0))
    assert lab.start == START


def test_belief_predict_then_update_with_observer():
    lab = LabSession(GRID)
    lab.belief_reset((5, 12))
    lab.belief_predict()
    assert len(lab.belief) == 5
    lab.place_observer((8, 12))
    assert lab.observer_facing == "E"
    lab.rotate_observer()
    lab.rotate_observer()
    assert lab.observer_facing == "W"
    removed = lab.belief_update()
    assert removed > 0
    assert len(lab.belief) == 5 - removed
    assert lab.belief.last_removed and lab.observer_view()
