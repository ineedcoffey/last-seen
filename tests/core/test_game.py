"""Turn-order rules of GameState (build guide, sections 3.3-3.12). Each test name is a rule."""

from conftest import level_from

from last_seen.core.actors import GuardState
from last_seen.core.belief import BeliefState
from last_seen.core.game import Action, GameState, Status

CORRIDOR = """
[grid]
#######
#P..$.#
#######
[guards]
g1 = 2,1
"""


def guard(state: GameState, gid: str):
    return next(g for g in state.guards if g.id == gid)


def test_illegal_move_does_not_advance_turn():
    state = GameState(level_from(CORRIDOR))
    assert not state.step(Action.UP)  # wall
    assert not state.step(Action.RIGHT)  # guard tile
    assert state.turn == 0
    assert state.step(Action.WAIT)
    assert state.turn == 1


def test_exit_without_treasure_does_not_win():
    state = GameState(level_from("[grid]\n######\n#$PE.#\n######\n"))
    state.step(Action.RIGHT)
    assert state.player.pos == (3, 1)
    assert state.status is Status.PLAYING


def test_exit_with_treasure_wins():
    state = GameState(level_from("[grid]\n#####\n#P$E#\n#####\n"))
    state.step(Action.RIGHT)
    assert state.player.has_treasure
    state.step(Action.RIGHT)
    assert state.status is Status.WON
    assert not state.step(Action.LEFT)  # the game is over


# Guard g1 starts at (6,1) facing west (its loop goes (6,1) -> (5,1)); the player is 4 away.
CHASE_MAP = """
[grid]
##########
#.P......#
#.......$#
##########
[guards]
g1 = 6,1 5,1
"""


def test_guard_sighting_starts_chase_without_alarm():
    state = GameState(level_from(CHASE_MAP))
    state.step(Action.WAIT)
    assert guard(state, "g1").state is GuardState.CHASE
    assert not state.alarm_active
    assert any("g1 spotted the player" in e for e in state.events)


def test_chasing_guard_runs_two_tiles():
    state = GameState(level_from(CHASE_MAP))
    state.step(Action.WAIT)
    assert guard(state, "g1").pos == (4, 1)
    assert guard(state, "g1").last_search.algorithm == "astar"


def test_chasing_guard_catches_the_player():
    state = GameState(level_from(CHASE_MAP))
    state.step(Action.WAIT)
    state.step(Action.WAIT)
    assert state.status is Status.LOST


def test_running_guard_cannot_jump_over_player():
    # g1 at (3,2) faces south and cannot see the player west of it at (2,2).
    # It is searching toward (1,2): its 2-tile run passes through the player's tile.
    state = GameState(
        level_from(
            """
            [grid]
            #######
            #.....#
            #.P...#
            #....$#
            #######
            [guards]
            g1 = 3,2
            """
        )
    )
    g = guard(state, "g1")
    assert not g.sees_player
    g.state = GuardState.SEARCH
    g.target = (1, 2)
    state.knowledge.last_seen = (1, 2)
    state.knowledge.belief = BeliefState((1, 2))
    state.step(Action.WAIT)
    assert state.status is Status.LOST
    assert g.pos == (2, 2)


def test_adjacent_guard_is_not_capture():
    state = GameState(level_from(CORRIDOR))
    for _ in range(3):
        state.step(Action.WAIT)
    assert state.status is Status.PLAYING


# A corridor (row 1) with a doorway at (3,2) into a room (row 3).
DOOR_MAP = """
[grid]
##########
#..P.....#
###.######
#.......$#
##########
[guards]
g1 = 8,1 7,1
"""


def test_lost_player_starts_belief_at_last_seen():
    state = GameState(level_from(DOOR_MAP))
    g = guard(state, "g1")
    assert g.sees_player and state.knowledge.last_seen == (3, 1)
    g.state = GuardState.CHASE  # as if it had been chasing already
    state.step(Action.DOWN)  # into the doorway, out of sight
    belief = state.knowledge.belief
    assert belief is not None
    assert state.player.pos in belief
    # It started at the last-seen tile; one PREDICT for the player's move, minus seen tiles.
    assert belief.tiles <= {(3, 1), (2, 1), (4, 1), (3, 2)}
    assert g.state is GuardState.SEARCH
    assert any("g1 lost the player, searching" in e for e in state.events)
    state.step(Action.DOWN)  # deeper into the room
    belief = state.knowledge.belief
    assert belief is not None and state.player.pos in belief
    assert (3, 3) in belief.last_added  # PREDICT grew it


LONG_MAP = """
[grid]
########################################
#......................................#
#$######################################
########################################
[guards]
g1 = 1,1
"""


def test_search_gives_up_after_15_turns_and_returns_to_route():
    row = "#......................................#"
    state = GameState(level_from(LONG_MAP.replace(row, row[:-2] + "P#")))
    g = guard(state, "g1")
    g.state = GuardState.SEARCH
    state.knowledge.last_seen = state.player.pos
    state.knowledge.belief = BeliefState(state.player.pos)
    states, events = [], []
    for _ in range(60):
        state.step(Action.WAIT)
        states.append(g.state)
        events.append(list(state.events))
    assert states[:15] == [GuardState.SEARCH] * 15
    assert states[15] is GuardState.RETURN
    assert "g1 gave up, returning" in events[15]
    assert states[-1] is GuardState.PATROL
    assert g.pos == (1, 1)
    assert state.knowledge.belief is None and state.knowledge.last_seen is None


HIDE_MAP = """
[grid]
##########
#..P.....#
#..H.....#
#.......$#
##########
[guards]
g1 = 8,1 7,1
"""


def test_hidden_player_is_invisible_and_tile_leaves_belief():
    state = GameState(level_from(HIDE_MAP))
    g = guard(state, "g1")
    g.state = GuardState.CHASE
    state.step(Action.DOWN)  # onto H at (3,2); g1 at (8,1) is 5.1 away and cannot see it
    assert state.player.hidden
    assert g.state is GuardState.SEARCH  # never detected
    belief = state.knowledge.belief
    assert (3, 2) in belief.last_removed  # g1 looked at the hiding tile and thought it empty
    assert (3, 2) not in belief
    state.step(Action.WAIT)
    assert not g.sees_player and state.status is Status.PLAYING


def test_player_seen_entering_hide_gets_caught():
    state = GameState(
        level_from(
            """
            [grid]
            #########
            #P......#
            #H......#
            #......$#
            #########
            [guards]
            g1 = 4,1 3,1
            """
        )
    )
    state.step(Action.DOWN)  # g1 at (4,1) sees (1,2): the player is exposed
    assert not state.player.hidden
    for _ in range(3):
        if state.status is not Status.PLAYING:
            break
        state.step(Action.WAIT)
    assert state.status is Status.LOST


ALARM_MAP = """
[grid]
####################
#..................#
#..................#
#.........P........#
#..................#
#.................$#
####################
[guards]
g1 = 4,5 3,5
g2 = 16,5 17,5
g3 = 1,1 1,2
[cameras]
c1 = wall:10,0 facing:S sweep:0..0 step:10
"""


def test_camera_alarm_calls_two_nearest_and_they_run():
    state = GameState(level_from(ALARM_MAP))
    assert state.alarm_active
    assert state.alarm_responders == ["g1", "g2"]
    assert any("c1 raised the alarm: g1, g2 respond" in e for e in state.events)
    before = {g.id: g.pos for g in state.guards}
    state.step(Action.WAIT)
    for gid in ("g1", "g2"):
        g = guard(state, gid)
        moved = abs(g.pos[0] - before[gid][0]) + abs(g.pos[1] - before[gid][1])
        assert g.state is GuardState.CHASE and g.responding and moved == 2
    g3 = guard(state, "g3")
    assert g3.state is GuardState.PATROL and g3.pos == (1, 2)


TRACK_MAP = """
[grid]
#####################
#$..................#
#...................#
#...................#
#...........P.......#
#...................#
#####################
[cameras]
c1 = wall:10,0 facing:S sweep:-30..30 step:10
"""


def test_camera_tracks_within_limits_then_loses():
    state = GameState(level_from(TRACK_MAP))
    cam = state.cameras[0]
    assert cam.tracking  # it sees the player at (12,4) from the start
    state.step(Action.LEFT)  # (11,4)
    assert cam.tracking and round(cam.offset, 1) == -18.4
    for _ in range(3):
        state.step(Action.LEFT)  # (8,4): the wanted angle is past the limit
    assert cam.tracking and cam.offset == 30
    for _ in range(3):
        state.step(Action.LEFT)  # (5,4): still inside the cone at the limit
    assert cam.tracking
    state.step(Action.LEFT)  # (4,4): outside the clamped cone
    assert not cam.tracking
    assert any("c1 lost the player" in e for e in state.events)


def test_alarm_ends_when_responders_return():
    # The player steps into a hiding spot at (9,2) that the camera cannot see (45 degrees off
    # its axis, outside the 60 degree cone); the responders search, find nothing and give up.
    text = ALARM_MAP.replace(
        "#..................#\n#.........P", "#.........P........#\n#.........."
    ).replace("#.........P........#\n", "#........HP........#\n", 1)
    state = GameState(level_from(text))
    assert state.player.pos == (10, 2) and state.alarm_active
    state.step(Action.LEFT)
    assert state.player.hidden
    states_seen = set()
    for _ in range(60):
        state.step(Action.WAIT)
        states_seen |= {guard(state, gid).state for gid in ("g1", "g2")}
        if not state.alarm_active:
            break
    assert GuardState.SEARCH in states_seen
    assert not state.alarm_active and state.alarm_responders == []
    assert "the alarm is over" in state.events
    assert state.status is Status.PLAYING


def test_guards_share_tile_in_corridor():
    state = GameState(
        level_from(
            """
            [grid]
            ##########
            #........#
            ##########
            #P......$#
            ##########
            [guards]
            g1 = 1,1 8,1
            g2 = 8,1 1,1
            """
        )
    )
    for _ in range(20):
        before = [g.pos for g in state.guards]
        assert state.step(Action.WAIT)
        assert [g.pos for g in state.guards] != before
    assert state.status is Status.PLAYING


def test_search_with_unreachable_belief_gives_up():
    state = GameState(level_from("[grid]\n#########\n#..H.$.P#\n#########\n[guards]\ng1 = 1,1\n"))
    g = guard(state, "g1")
    g.state = GuardState.SEARCH
    state.knowledge.last_seen = (7, 1)
    state.knowledge.belief = BeliefState((7, 1))
    state.step(Action.WAIT)
    assert "g1 gave up, returning" in state.events
    assert g.last_target_search is not None and not g.last_target_search.found
    assert g.state is GuardState.PATROL  # it was already on its resume tile


def test_sensing_lists_unseen_nearby_observers():
    state = GameState(
        level_from(
            """
            [grid]
            ##############
            #P..#........#
            #...#........#
            #...........$#
            ##############
            [guards]
            g1 = 5,1
            g2 = 12,1
            g3 = 2,3
            """
        )
    )
    assert (2, 3) in state.player_view()
    assert state.sensed() == [("guard", "g1", (5, 1))]


def test_ghost_mode_never_detects():
    state = GameState(
        level_from(
            """
            [grid]
            ########
            #..P...#
            #.....$#
            ########
            [guards]
            g1 = 6,1 1,1
            """
        ),
        ghost=True,
    )
    walked_over = False
    for _ in range(12):
        state.step(Action.WAIT)
        walked_over |= (3, 1) in state.guard_steps_this_turn
    assert walked_over  # the guard walked through the player's tile without catching them
    assert state.status is Status.PLAYING
    assert all(g.state is GuardState.PATROL for g in state.guards)
    assert state.knowledge.last_seen is None


def test_set_chase_algorithm_switches_chase_search():
    state = GameState(level_from(CHASE_MAP))
    state.set_chase_algorithm("greedy")
    state.step(Action.WAIT)
    assert guard(state, "g1").last_search.algorithm == "greedy"


def test_event_log_keeps_history_across_turns():
    state = GameState(level_from(CHASE_MAP))
    state.step(Action.WAIT)
    state.step(Action.WAIT)
    assert "t1: g1 spotted the player" in state.log
    assert state.log[-1] == "t2: caught by g1"
