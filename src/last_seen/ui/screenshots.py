"""Render poster screenshots headless: `uv run python -m last_seen.ui.screenshots`.

Scenes are not staged by editing the state: each one is a real game position, found by a
small beam search over player actions (or the solver's solution), then drawn exactly as
the game draws it. Output: docs/figures/screens/.
"""

from __future__ import annotations

import copy
import os
from collections.abc import Callable

from last_seen.config import ROOT
from last_seen.core.actors import GuardState
from last_seen.core.game import Action, GameState, Status
from last_seen.core.solver import solve

OUT = ROOT / "docs" / "figures" / "screens"
Predicate = Callable[[GameState], bool]


def _clone(state: GameState) -> GameState:
    """Deep copy that shares the immutable level, grid and config."""
    memo = {id(state.level): state.level, id(state.grid): state.grid, id(state.cfg): state.cfg}
    return copy.deepcopy(state, memo)


def find_state(
    start: GameState, predicate: Predicate, max_turns: int = 60, beam: int = 120
) -> GameState | None:
    """Breadth-first over player actions, keeping at most `beam` new states per turn."""
    layer = [start]
    seen: set[tuple] = set()
    for _ in range(max_turns):
        nxt: list[GameState] = []
        for state in layer:
            for action in Action:
                if not state.legal(action):
                    continue
                child = _clone(state)
                child.step(action)
                if child.status is not Status.PLAYING:
                    continue
                if predicate(child):
                    return child
                key = (
                    child.player.pos,
                    child.player.hidden,
                    child.alarm_active,
                    tuple((g.pos, g.state) for g in child.guards),
                )
                if key not in seen:
                    seen.add(key)
                    nxt.append(child)
        layer = nxt[:beam]
    return None


def _chasing(s: GameState) -> bool:
    return any(g.state is GuardState.CHASE and g.last_search is not None for g in s.guards)


def _searching(s: GameState) -> bool:
    b = s.knowledge.belief
    return b is not None and len(b) >= 6 and any(g.state is GuardState.SEARCH for g in s.guards)


def _alarm(s: GameState) -> bool:
    return s.alarm_active and any(g.responding and g.last_search for g in s.guards)


def main() -> None:
    """Render every screenshot into docs/figures/screens/."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    from last_seen.ui.app import App
    from last_seen.ui.scenes.game_scene import GameScene
    from last_seen.ui.scenes.lab_scene import LabScene

    OUT.mkdir(parents=True, exist_ok=True)
    app = App()

    def shoot_game(state: GameState, name: str, *, debug: bool) -> None:
        scene = GameScene(app)
        scene.state, scene.debug, scene.elapsed = state, debug, state.turn * 1.5
        app.push(scene)
        app.frame([], 0.0)
        pygame.image.save(app.screen, str(OUT / name))
        app.pop()
        print(f"saved {name} (turn {state.turn})")

    fresh = GameState(app.level, app.cfg)
    solution = solve(app.level, app.cfg)
    if solution is not None:
        play = GameState(app.level, app.cfg)
        for action in solution.actions[:60]:
            play.step(action)
        shoot_game(play, "play_fog.png", debug=False)
        for action in solution.actions[60:]:
            play.step(action)
        shoot_game(play, "win.png", debug=False)
    for name, predicate in (
        ("debug_chase.png", _chasing),
        ("search_belief.png", _searching),
        ("camera_alarm.png", _alarm),
    ):
        found = find_state(fresh, predicate)
        if found is None:
            print(f"no position found for {name}")
            continue
        shoot_game(found, name, debug=True)

    for algorithm in ("astar", "greedy"):
        lab = LabScene(app)
        lab.lab.set_algorithm(algorithm)
        lab.lab.run_all()
        app.push(lab)
        app.frame([], 0.0)
        pygame.image.save(app.screen, str(OUT / f"lab_{algorithm}.png"))
        app.pop()
        print(f"saved lab_{algorithm}.png")
    pygame.quit()


if __name__ == "__main__":
    main()
