# Algorithm comparison

300 random reachable start-goal pairs of guard-walkable tiles on the main map (seed 465). Optimal cost = BFS cost (every step costs 1).

| Algorithm | Mean nodes expanded | Mean path cost | Optimal paths | Mean cost / optimal | Mean time (ms) |
|---|---:|---:|---:|---:|---:|
| A* | 44.9 | 22.29 | 100% | 1.000 | 0.0707 |
| Greedy Best-First | 39.2 | 24.62 | 61% | 1.089 | 0.0567 |
| BFS | 294.5 | 22.29 | 100% | 1.000 | 0.3393 |

- A* expands 6.6x fewer nodes than BFS and still finds optimal paths.
- Greedy expands 13% fewer nodes than A*, but its path is longer than optimal in 39% of pairs (on average 8.9% longer).
