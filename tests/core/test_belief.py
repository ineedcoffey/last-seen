import random

from last_seen.core.belief import BeliefState
from last_seen.core.grid import Grid, player_neighbors

OPEN = Grid(["#######"] + ["#.....#"] * 5 + ["#######"])


def test_predict_adds_open_neighbours():
    b = BeliefState((3, 3))
    b.predict(OPEN)
    assert len(b) == 5
    assert b.last_added == {(3, 2), (4, 3), (3, 4), (2, 3)}


def test_predict_includes_hide_excludes_walls():
    g = Grid(["#####", "#.H.#", "#.#.#", "#####"])
    b = BeliefState((1, 1))
    b.predict(g)
    assert b.tiles == {(1, 1), (2, 1), (1, 2)}
    b.predict(g)
    assert (2, 2) not in b and (3, 1) in b


def test_update_removes_seen():
    b = BeliefState((3, 3))
    b.predict(OPEN)
    b.update([(3, 2), (4, 3), (5, 5)])
    assert b.tiles == {(3, 3), (3, 4), (2, 3)}
    assert b.last_removed == {(3, 2), (4, 3)}  # (5, 5) was never in the belief


def test_update_accumulates_removed_within_a_turn():
    b = BeliefState((3, 3))
    b.predict(OPEN)
    b.update([(3, 2)])
    b.update([(4, 3)])
    assert b.last_removed == {(3, 2), (4, 3)}


def test_begin_turn_clears_markers():
    b = BeliefState((3, 3))
    b.predict(OPEN)
    b.update([(3, 2)])
    b.begin_turn()
    assert b.last_added == frozenset() and b.last_removed == frozenset()
    assert len(b) == 4


def test_reset_and_empty():
    b = BeliefState((3, 3))
    b.update([(3, 3)])
    assert b.is_empty() and len(b) == 0
    b.reset((1, 1))
    assert b.tiles == {(1, 1)} and not b.is_empty()


def test_invariant_random_walk():
    """While the player is unseen, the player's real tile is always in the belief."""
    rng = random.Random(465)
    grid = Grid(["############"] + ["#..........#"] * 8 + ["############"])
    tiles = grid.walkable_positions()
    nb = player_neighbors(grid)
    player = (5, 5)
    b = BeliefState(player)
    for _ in range(300):
        b.begin_turn()
        player = rng.choice([player, *nb(player)])
        b.predict(grid)
        seen = {t for t in rng.sample(tiles, 25) if t != player}
        b.update(seen)
        assert player in b
