"""Print the solver's solution: `uv run python -m last_seen.tools.solve [map]`."""

from __future__ import annotations

import sys
import time
from pathlib import Path

from last_seen.config import DEFAULT, MAIN_MAP
from last_seen.core.mapfile import load_level
from last_seen.core.solver import actions_to_text, naive_route_is_safe, shortest_route, solve


def main(argv: list[str] | None = None) -> None:
    """Solve a map and print turns, waits and the action string."""
    args = sys.argv[1:] if argv is None else argv
    level = load_level(Path(args[0]) if args else MAIN_MAP)
    t0 = time.perf_counter()
    solution = solve(level, DEFAULT)
    elapsed = time.perf_counter() - t0
    shortest = len(shortest_route(level)) - 1
    print(f"map: {level.name}")
    print(f"shortest route (ignoring guards): {shortest} moves")
    print(f"naive shortest route is safe: {naive_route_is_safe(level, DEFAULT)}")
    if solution is None:
        print(f"no solution within {DEFAULT.SOLVER_MAX_TURNS} turns ({elapsed:.1f} s)")
        return
    print(f"solution: {solution.turns} turns, {solution.waits} waits ({elapsed:.1f} s)")
    print(f"ratio to shortest route: {solution.turns / shortest:.2f}")
    print("actions (U R D L = move, . = wait):")
    print(actions_to_text(solution.actions))


if __name__ == "__main__":
    main()
