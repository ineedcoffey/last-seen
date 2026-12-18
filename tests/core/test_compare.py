import csv

import pytest

from last_seen.config import MAIN_MAP
from last_seen.core.grid import guard_neighbors
from last_seen.core.mapfile import load_level
from last_seen.core.search import bfs
from last_seen.experiments.compare import (
    COLUMNS,
    run_comparison,
    sample_pairs,
    write_outputs,
)

LEVEL = load_level(MAIN_MAP)


@pytest.fixture(scope="module")
def rows():
    return run_comparison(LEVEL, sample_pairs(LEVEL.grid, 40, 465))


def test_pairs_are_reachable_and_deterministic():
    pairs = sample_pairs(LEVEL.grid, 30, 465)
    assert pairs == sample_pairs(LEVEL.grid, 30, 465)
    assert len(pairs) == 30
    nb = guard_neighbors(LEVEL.grid)
    for start, goal in pairs:
        assert start != goal
        assert bfs(nb, start, goal).found


def test_three_rows_per_pair(rows):
    assert len(rows) == 3 * 40
    assert {r["algorithm"] for r in rows} == {"astar", "greedy", "bfs"}


def test_astar_and_bfs_costs_equal_in_results(rows):
    for r in rows:
        if r["algorithm"] in ("astar", "bfs"):
            assert r["path_cost"] == r["optimal_cost"]


def test_greedy_cost_never_below_optimal(rows):
    for r in rows:
        assert r["path_cost"] >= r["optimal_cost"]


def test_outputs_written(rows, tmp_path):
    write_outputs(rows, tmp_path)
    with (tmp_path / "results.csv").open() as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUMNS
        assert len(list(reader)) == len(rows)
    for name in ("nodes_expanded", "nodes_vs_distance", "path_quality", "runtime"):
        assert (tmp_path / f"{name}.png").stat().st_size > 10_000
    summary = (tmp_path / "summary.md").read_text()
    assert "| A* |" in summary and "| BFS |" in summary
