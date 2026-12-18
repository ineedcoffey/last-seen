"""Stealth solver: proves a map can be won without ever being detected (section 5.3).

Key idea: if the player is never detected, guards only patrol and cameras only sweep, so
the world does not depend on the player. We record that world once (the *timeline*,
using the real GameState in ghost mode), then run BFS over (turn, position, has_treasure,
hidden) to find the shortest safe sequence of actions.
"""

from __future__ import annotations

from dataclasses import dataclass

from last_seen.config import DEFAULT, Config
from last_seen.core.game import Action, GameState
from last_seen.core.grid import Pos, Tile, player_neighbors
from last_seen.core.mapfile import Level
from last_seen.core.search import astar

PlayerState = tuple[Pos, bool, bool]  # (position, has_treasure, hidden)
_ORDER = (Action.UP, Action.RIGHT, Action.DOWN, Action.LEFT, Action.WAIT)
_WIN = "win"


@dataclass(frozen=True)
class Timeline:
    """Per turn t (t = 0 is the initial perceive): what observers see at the end of the turn,
    which tiles guards stepped on during the turn, and where the guards ended."""

    visible: list[frozenset[Pos]]
    guard_steps: list[frozenset[Pos]]
    guard_end: list[frozenset[Pos]]


@dataclass(frozen=True)
class Solution:
    """A winning action sequence and how many of its actions are waits."""

    actions: tuple[Action, ...]
    waits: int

    @property
    def turns(self) -> int:
        """Number of turns the solution takes."""
        return len(self.actions)


def build_timeline(level: Level, cfg: Config, turns: int) -> Timeline:
    """Run a ghost GameState (never detected, always waiting) and record every turn."""
    state = GameState(level, cfg, ghost=True)
    visible = [state.visible_to_observers()]
    steps: list[frozenset[Pos]] = [frozenset()]
    ends = [frozenset(g.pos for g in state.guards)]
    for _ in range(turns):
        state.step(Action.WAIT)
        visible.append(state.visible_to_observers())
        steps.append(frozenset(state.guard_steps_this_turn))
        ends.append(frozenset(g.pos for g in state.guards))
    return Timeline(visible, steps, ends)


def _move(
    level: Level, tl: Timeline, t: int, st: PlayerState, action: Action
) -> PlayerState | str | None:
    """Apply the game rules for turn t+1. Returns the new state, _WIN, or None if unsafe."""
    pos, has_treasure, hidden = st
    dx, dy = action.delta
    p = (pos[0] + dx, pos[1] + dy)
    grid = level.grid
    if not grid.walkable(p) or p in tl.guard_end[t]:
        return None  # illegal: a wall or a guard's tile
    has_treasure = has_treasure or p == level.treasure
    if p == level.exit and has_treasure:
        return _WIN  # the win check comes before anyone looks (turn phase 4)
    on_hide = grid.tile(p) is Tile.HIDE
    if p != pos:
        hidden = on_hide and p not in tl.visible[t]  # entering H unseen hides the player
    if not hidden and (p in tl.visible[t] or p in tl.visible[t + 1]):
        return None  # seen in perceive phase 6 or 10
    if p in tl.guard_steps[t + 1]:
        return None  # a guard walks onto the tile
    return (p, has_treasure, hidden)


def solve(level: Level, cfg: Config = DEFAULT, max_turns: int | None = None) -> Solution | None:
    """Breadth-first search by turn layers: the first win found uses the fewest turns."""
    horizon = cfg.SOLVER_MAX_TURNS if max_turns is None else max_turns
    tl = build_timeline(level, cfg, horizon)
    start: PlayerState = (level.start, False, False)
    if level.start in tl.visible[0]:
        return None
    layer: dict[PlayerState, tuple[PlayerState, Action] | None] = {start: None}
    history: list[dict[PlayerState, tuple[PlayerState, Action] | None]] = [layer]
    for t in range(horizon):
        nxt: dict[PlayerState, tuple[PlayerState, Action] | None] = {}
        for st in layer:
            for action in _ORDER:
                result = _move(level, tl, t, st, action)
                if result == _WIN:
                    return _rebuild(history, st, action)
                if isinstance(result, tuple) and result not in nxt:
                    nxt[result] = (st, action)
        if not nxt:
            return None
        history.append(nxt)
        layer = nxt
    return None


def _rebuild(history: list[dict], last: PlayerState, final: Action) -> Solution:
    """Follow parent links back through the layers to list the actions."""
    actions = [final]
    st = last
    for layer in reversed(history):
        link = layer[st]
        if link is None:
            break
        st, action = link
        actions.append(action)
    actions.reverse()
    waits = sum(1 for a in actions if a is Action.WAIT)
    return Solution(tuple(actions), waits)


def shortest_route(level: Level) -> tuple[Pos, ...]:
    """A* shortest route start -> treasure -> exit, ignoring guards and cameras."""
    nb = player_neighbors(level.grid)
    first = astar(nb, level.start, level.treasure).path
    second = astar(nb, level.treasure, level.exit).path
    if first is None or second is None:
        raise ValueError("the treasure or the exit cannot be reached")
    return first + second[1:]


def route_actions(route: tuple[Pos, ...]) -> list[Action]:
    """Turn a tile route into the matching move actions."""
    by_delta = {a.delta: a for a in Action}
    return [by_delta[(b[0] - a[0], b[1] - a[1])] for a, b in zip(route, route[1:], strict=False)]


def naive_route_is_safe(level: Level, cfg: Config = DEFAULT) -> bool:
    """Would walking the shortest route without ever waiting be safe? (It should not be.)"""
    actions = route_actions(shortest_route(level))
    tl = build_timeline(level, cfg, len(actions) + 1)
    st: PlayerState = (level.start, False, False)
    if level.start in tl.visible[0]:
        return False
    for t, action in enumerate(actions):
        result = _move(level, tl, t, st, action)
        if result == _WIN:
            return True
        if result is None or isinstance(result, str):
            return False
        st = result
    return False


def actions_to_text(actions: tuple[Action, ...] | list[Action]) -> str:
    """Compact action string: U R D L for moves, '.' for waiting."""
    letters = {Action.UP: "U", Action.RIGHT: "R", Action.DOWN: "D", Action.LEFT: "L"}
    return "".join(letters.get(a, ".") for a in actions)
