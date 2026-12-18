from conftest import test_map

from last_seen.config import DEFAULT
from last_seen.core.game import GameState, Status
from last_seen.core.solver import build_timeline, naive_route_is_safe, solve


def test_timeline_records_each_turn():
    level = test_map("needs_wait.txt")
    tl = build_timeline(level, DEFAULT, 10)
    assert len(tl.visible) == len(tl.guard_end) == len(tl.guard_steps) == 11
    assert tl.guard_end[0] == {(6, 1)}
    assert tl.guard_steps[1] == {(6, 2)} and tl.guard_end[1] == {(6, 2)}
    assert tl.guard_steps[0] == frozenset()


def test_needs_waiting_map():
    level = test_map("needs_wait.txt")
    solution = solve(level, DEFAULT, 100)
    assert solution is not None
    assert solution.waits >= 1
    assert solution.turns == len(solution.actions)
    assert not naive_route_is_safe(level, DEFAULT)


def test_unsolvable_returns_none():
    assert solve(test_map("blocked_door.txt"), DEFAULT, 40) is None


def test_solution_wins_in_real_game():
    level = test_map("needs_wait.txt")
    solution = solve(level, DEFAULT, 100)
    state = GameState(level, DEFAULT)
    for action in solution.actions:
        assert state.step(action)
        assert state.knowledge.last_seen is None  # never detected
    assert state.status is Status.WON
