# Grid Arrow Solver

**English** · [한국어](README.ko.md)

While solving a puzzle, I wondered whether a computer could figure out which arrows to remove first. I drew each arrow as a path on a grid and used a graph to track which paths blocked each other. That gave me a removal order. Working backward from that idea also gave me a way to **generate puzzles that always have a solution**.

Grid Arrow Solver generates a board, finds a solution, and checks each move by replaying it on the grid. It uses only the Python standard library and requires Python 3.10 or later.

## Quick start

Run this command from the project directory to open an 8 × 12 board with 14 arrows.

```sh
python simulate.py --seed 42 --view
```

**Green** arrows can leave the board now. For each **gray** arrow, the panel on the right lists the arrows blocking its exit. The number in each circle identifies the arrow.

The viewer uses Tkinter and has Korean controls.

| Control | What it does |
| --- | --- |
| 이전 / 다음 or ← / → | Step back or advance one round. |
| 자동 재생 / 일시 정지 | Play or pause the solution. Press play after the last round to restart. |
| 새 맵 | Generate a new board with the same settings and the next seed. Available only for generated boards. |

To see the grid after every round in a terminal, run the following command. This mode works without Tkinter.

```sh
python simulate.py --seed 42 --trace
```

With the default settings and seed 42, the solver clears all 14 arrows in four rounds. Here are the summary lines from the trace.

```text
Round  1  remove 01, 04, 05, 09, 10, 12, 13, 14  |  6 left
Round  2  remove 06, 07, 08, 11  |  2 left
Round  3  remove 02  |  1 left
Round  4  remove 03  |  0 left
Cleared (replay verified)
```

## Generate, save, and load boards

The first command generates a board and saves its initial state. The second opens that exact board in the viewer.

```sh
python simulate.py --rows 12 --cols 18 --count 32 --max-length 8 --seed 7 --save map.json
python simulate.py --load map.json --view
```

| Option | Default | Description |
| --- | --- | --- |
| `--rows`, `--cols` | 8, 12 | Number of rows and columns. |
| `--count` | 14 | Number of arrows, from 1 to `(rows * cols) // 2`. |
| `--max-length` | 7 | Maximum number of cells per arrow. Must be at least 2. |
| `--seed` | Random | An integer that reproduces a board with the same settings and generator version. |
| `--save` | Off | Write the initial board to a new JSON file. Existing files are never overwritten. |
| `--load` | Off | Read the dimensions and paths from a JSON file. Generation settings are ignored. |

Save a board as JSON to keep it across generator versions. A hand-written board may have no complete solution. In that case the solver plays every possible round, lists the remaining arrows, and exits with status code 1.

## Worked example

Each letter marks a cell belonging to one arrow. The direction symbol marks its head. Dots represent empty cells.

```text
A  A→  ·  B   ·   ·
A  ·   ·  B↓  ·   ·
·  ·   ·  ·   D   D→
·  ·   C  C   C→  ·
```

A points right, but B stands in its way. B points down toward the body of C. D already sits at the right edge.

| Round | Remove | Why |
| --- | --- | --- |
| 1 | C, D | Both have a clear path to the right edge. |
| 2 | B | Removing C clears the column below B. |
| 3 | A | Removing B clears the row to the right of A. |

You can pass the same board directly to `solve()` in Python.

```python
from solver import solve

paths = {
    "A": [(1, 0), (0, 0), (0, 1)],
    "B": [(0, 3), (1, 3)],
    "C": [(3, 2), (3, 3), (3, 4)],
    "D": [(2, 4), (2, 5)],
}
print(solve(4, 6, paths))
# Solution(rounds=[['C', 'D'], ['B'], ['A']], blocked=[])
```

Coordinates are zero-based `(row, column)` pairs starting at the top left. Rows increase downward and columns increase to the right. List each path from tail to head, moving one cell up, down, left, or right at each step. Each cell can appear only once across all paths. The final two cells determine the exit direction.

## How the solver works

1. **Build the grid.** In [solver.py](solver.py), `build_grid()` checks bounds, overlaps, and adjacency, then labels each occupied cell with its arrow ID.
2. **Find blockers.** `blockers()` scans from the cell ahead of each head to the edge. It records each blocking arrow once, even if several of its cells lie in the way. An arrow can block itself if its body bends across its exit.
3. **Sort by dependency.** `solve()` builds a reverse index of arrows waiting for each blocker. It removes all currently free arrows in one round, then updates only the arrows that depended on them. This is a topological sort in rounds.
4. **Verify the replay.** In [simulate.py](simulate.py), `replay()` scans the remaining grid independently before each round. It clears cells only if the planned group matches the full set of arrows that can leave. It also checks the final set of blocked arrows.

Removing an arrow can only free cells, so arrows in the same round can leave in any order. If progress stops, `blocked` contains arrows caught in cycles and any arrows that depend on those cycles.

For an H × W grid with N arrows, let R be the total number of cells visited by the forward scans and E the number of distinct blocking relationships. Building and scanning the grid takes O(HW + R). Processing dependencies takes O(N + E). Sorting IDs for consistent output adds at most O(N log N). Replay verification scans the remaining paths again each round and has a separate cost.

## Why generated boards are solvable

[generator.py](generator.py) starts with an empty grid. It picks a head position and direction with a clear exit, then grows the tail one random step at a time. The tail must avoid occupied cells and the arrow’s own exit line.

**The last arrow placed can always leave immediately.** Removing it restores the previous board. Repeating that argument gives a valid solution in reverse placement order. The generator shuffles the IDs, and the solver computes its own solution.

If four attempts fail to fit the requested number of arrows, the generator switches to two-cell paths. It points all arrows in each row toward the same edge and uses vertical paths in any spare column. The vertical paths can leave first, followed by each row from its exit inward. The generator may transpose this layout. Dense boards can therefore have simpler shapes.

## Tests

```sh
python -m unittest -v
```

The tests cover bent paths, self-blocking arrows, cycles, invalid removal orders, narrow and full boards, reproducible seeds, and JSON round trips.
