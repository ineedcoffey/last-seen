"""Compare A*, Greedy Best-First and BFS on the game map (build guide, section 6).

`uv run python -m last_seen.experiments.compare [--map M] [--pairs 300] [--seed 465]
[--out docs/figures]` samples reachable start-goal pairs of guard-walkable tiles, runs the
three searches on each pair, and writes results.csv, four charts and summary.md.
"""

from __future__ import annotations

import argparse
import csv
import random
import textwrap
from collections.abc import Sequence
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")  # no window: render straight to PNG files
import matplotlib.pyplot as plt  # noqa: E402

from last_seen.config import MAIN_MAP, ROOT  # noqa: E402
from last_seen.core.grid import Grid, Pos, Tile, guard_neighbors  # noqa: E402
from last_seen.core.mapfile import Level, load_level  # noqa: E402
from last_seen.core.search import DISPLAY_NAMES, SEARCHES, bfs  # noqa: E402

ALGORITHMS = ("astar", "greedy", "bfs")
COLUMNS = [
    "pair_id",
    "start",
    "goal",
    "algorithm",
    "nodes_expanded",
    "path_cost",
    "optimal_cost",
    "time_ms",
]
# One fixed colour per algorithm in every chart (validated for colour-blind separation).
COLORS = {"astar": "#257de0", "greedy": "#f47230", "bfs": "#00b894"}
TEXT, GRID_INK = "#191919", "#e6e6e6"

Row = dict[str, object]


def sample_pairs(grid: Grid, n: int, seed: int) -> list[tuple[Pos, Pos]]:
    """n distinct-tile pairs of guard-walkable tiles that are connected (fixed seed)."""
    rng = random.Random(seed)
    tiles = [p for p in grid.walkable_positions() if grid.tile(p) is not Tile.HIDE]
    nb = guard_neighbors(grid)
    pairs: list[tuple[Pos, Pos]] = []
    while len(pairs) < n:
        start, goal = rng.choice(tiles), rng.choice(tiles)
        if start != goal and bfs(nb, start, goal).found:
            pairs.append((start, goal))
    return pairs


def run_comparison(level: Level, pairs: Sequence[tuple[Pos, Pos]]) -> list[Row]:
    """Run every algorithm on every pair; BFS gives the optimal cost (unit step costs)."""
    nb = guard_neighbors(level.grid)
    rows: list[Row] = []
    for pair_id, (start, goal) in enumerate(pairs):
        results = {name: SEARCHES[name](nb, start, goal) for name in ALGORITHMS}
        optimal = results["bfs"].cost
        for name in ALGORITHMS:
            r = results[name]
            rows.append(
                {
                    "pair_id": pair_id,
                    "start": f"{start[0]},{start[1]}",
                    "goal": f"{goal[0]},{goal[1]}",
                    "algorithm": name,
                    "nodes_expanded": r.nodes_expanded,
                    "path_cost": r.cost,
                    "optimal_cost": optimal,
                    "time_ms": round(r.time_ms, 4),
                }
            )
    return rows


def _by_algorithm(rows: list[Row], key: str) -> dict[str, list[float]]:
    return {a: [float(r[key]) for r in rows if r["algorithm"] == a] for a in ALGORITHMS}


def summarize(rows: list[Row]) -> dict[str, dict[str, float]]:
    """Mean nodes, cost, optimality share, cost ratio and time per algorithm."""
    out: dict[str, dict[str, float]] = {}
    for a in ALGORITHMS:
        mine = [r for r in rows if r["algorithm"] == a]
        ratios = [
            float(r["path_cost"]) / float(r["optimal_cost"]) for r in mine if r["optimal_cost"]
        ]
        out[a] = {
            "nodes": mean(float(r["nodes_expanded"]) for r in mine),
            "cost": mean(float(r["path_cost"]) for r in mine),
            "optimal_share": sum(r["path_cost"] == r["optimal_cost"] for r in mine) / len(mine),
            "ratio": mean(ratios) if ratios else 1.0,
            "time_ms": mean(float(r["time_ms"]) for r in mine),
        }
    return out


def write_outputs(rows: list[Row], out_dir: Path) -> None:
    """results.csv, the four PNG charts and summary.md."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    stats = summarize(rows)
    _chart_nodes(stats, out_dir / "nodes_expanded.png")
    _chart_nodes_vs_distance(rows, out_dir / "nodes_vs_distance.png")
    _chart_path_quality(rows, stats, out_dir / "path_quality.png")
    _chart_runtime(stats, out_dir / "runtime.png")
    _write_summary(rows, stats, out_dir / "summary.md")


# ----------------------------------------------------------------- charts


def _style(ax: plt.Axes, title: str, xlabel: str, ylabel: str) -> None:
    """Recessive grid and axes; the title states the finding."""
    ax.set_title(textwrap.fill(title, 64), fontsize=12, color=TEXT, loc="left", pad=12)
    ax.set_xlabel(xlabel, color=TEXT)
    ax.set_ylabel(ylabel, color=TEXT)
    ax.grid(axis="y", color=GRID_INK, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    ax.tick_params(colors=TEXT)


def _bar_chart(values: dict[str, float], fmt: str, title: str, ylabel: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.2))
    names = [DISPLAY_NAMES[a] for a in ALGORITHMS]
    heights = [values[a] for a in ALGORITHMS]
    bars = ax.bar(
        names,
        heights,
        width=0.55,
        color=[COLORS[a] for a in ALGORITHMS],
        edgecolor="white",
        linewidth=2,
    )
    for bar, value in zip(bars, heights, strict=True):  # direct labels: no colour-only reading
        ax.annotate(
            fmt.format(value),
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            xytext=(0, 3),
            textcoords="offset points",
            color=TEXT,
            fontsize=11,
        )
    _style(ax, title, "", ylabel)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _chart_nodes(stats: dict[str, dict[str, float]], path: Path) -> None:
    a, g, b = (stats[k]["nodes"] for k in ALGORITHMS)
    title = (
        f"A* expands {b / a:.1f}x fewer nodes than BFS; "
        f"Greedy expands the fewest ({g:.0f} on average)"
    )
    _bar_chart(
        {k: stats[k]["nodes"] for k in ALGORITHMS},
        "{:.1f}",
        title,
        "mean nodes expanded per search",
        path,
    )


def _chart_runtime(stats: dict[str, dict[str, float]], path: Path) -> None:
    fastest = min(ALGORITHMS, key=lambda k: stats[k]["time_ms"])
    title = f"Every search takes well under a millisecond; {DISPLAY_NAMES[fastest]} is fastest"
    _bar_chart(
        {k: stats[k]["time_ms"] for k in ALGORITHMS},
        "{:.3f} ms",
        title,
        "mean time per search (ms)",
        path,
    )


def _chart_nodes_vs_distance(rows: list[Row], path: Path, bin_width: int = 5) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for a in ALGORITHMS:
        bins: dict[int, list[float]] = {}
        for r in rows:
            if r["algorithm"] == a:
                key = int(r["optimal_cost"]) // bin_width
                bins.setdefault(key, []).append(float(r["nodes_expanded"]))
        xs = sorted(bins)
        centers = [k * bin_width + bin_width / 2 for k in xs]
        ys = [mean(bins[k]) for k in xs]
        ax.plot(
            centers,
            ys,
            color=COLORS[a],
            linewidth=2,
            marker="o",
            markersize=5,
            label=DISPLAY_NAMES[a],
        )
    _style(
        ax,
        "BFS grows with distance much faster than A* and Greedy",
        f"optimal path length (bins of {bin_width} steps)",
        "mean nodes expanded",
    )
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _chart_path_quality(rows: list[Row], stats: dict[str, dict[str, float]], path: Path) -> None:
    ratios = [
        float(r["path_cost"]) / float(r["optimal_cost"])
        for r in rows
        if r["algorithm"] == "greedy" and r["optimal_cost"]
    ]
    worse = 1 - stats["greedy"]["optimal_share"]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    top = max(ratios)
    # Bins centred on 1.00, 1.05, ... so the first bar is exactly the optimal paths.
    edges = [0.975 + i * 0.05 for i in range(int((top - 0.975) / 0.05) + 2)]
    ax.hist(ratios, bins=edges, color=COLORS["greedy"], edgecolor="white", linewidth=1.5)
    _style(
        ax,
        f"Greedy finds a longer path than optimal in {worse:.0%} of pairs "
        f"(A* and BFS: always optimal)",
        "Greedy path cost / optimal cost (1.0 = optimal)",
        "number of start-goal pairs",
    )
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _write_summary(rows: list[Row], stats: dict[str, dict[str, float]], path: Path) -> None:
    pairs = len(rows) // len(ALGORITHMS)
    lines = [
        "# Algorithm comparison",
        "",
        f"{pairs} random reachable start-goal pairs of guard-walkable tiles on the main map "
        "(seed 465). Optimal cost = BFS cost (every step costs 1).",
        "",
        "| Algorithm | Mean nodes expanded | Mean path cost | Optimal paths | "
        "Mean cost / optimal | Mean time (ms) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for a in ALGORITHMS:
        s = stats[a]
        lines.append(
            f"| {DISPLAY_NAMES[a]} | {s['nodes']:.1f} | {s['cost']:.2f} | "
            f"{s['optimal_share']:.0%} | {s['ratio']:.3f} | {s['time_ms']:.4f} |"
        )
    a, g, b = (stats[k]["nodes"] for k in ALGORITHMS)
    lines += [
        "",
        f"- A* expands {b / a:.1f}x fewer nodes than BFS and still finds optimal paths.",
        f"- Greedy expands {1 - g / a:.0%} fewer nodes than A*, but its path is longer than "
        f"optimal in {1 - stats['greedy']['optimal_share']:.0%} of pairs "
        f"(on average {stats['greedy']['ratio'] - 1:.1%} longer).",
        "",
    ]
    path.write_text("\n".join(lines))


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Compare A*, Greedy and BFS on a map.")
    parser.add_argument("--map", type=Path, default=MAIN_MAP)
    parser.add_argument("--pairs", type=int, default=300)
    parser.add_argument("--seed", type=int, default=465)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "figures")
    args = parser.parse_args(argv)
    level = load_level(args.map)
    rows = run_comparison(level, sample_pairs(level.grid, args.pairs, args.seed))
    write_outputs(rows, args.out)
    print((args.out / "summary.md").read_text())


if __name__ == "__main__":
    main()
