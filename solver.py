"""Find removal rounds for directed paths on a rectangular grid."""

from collections.abc import Mapping, Sequence
from typing import NamedTuple

Cell = tuple[int, int]
Paths = Mapping[str, Sequence[Cell]]


class Solution(NamedTuple):
    rounds: list[list[str]]
    blocked: list[str]


def build_grid(rows: int, cols: int, paths: Paths) -> list[list[str | None]]:
    """Validate the geometry and label each occupied cell."""
    if type(rows) is not int or type(cols) is not int or rows <= 0 or cols <= 0:
        raise ValueError("Grid dimensions must be positive")
    grid: list[list[str | None]] = [[None] * cols for _ in range(rows)]
    for name, path in paths.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each arrow needs a nonempty string ID")
        if len(path) < 2:
            raise ValueError(f"{name} needs at least two cells")
        for i, (r, c) in enumerate(path):
            if type(r) is not int or type(c) is not int or not (0 <= r < rows and 0 <= c < cols):
                raise ValueError(f"{name} leaves the grid at {(r, c)}")
            if grid[r][c] is not None:
                raise ValueError(f"Cell {(r, c)} is occupied twice")
            if i:
                pr, pc = path[i - 1]
                if abs(r - pr) + abs(c - pc) != 1:
                    raise ValueError(f"{name} must move one orthogonal cell at a time")
            grid[r][c] = name

    return grid


def blockers(rows: int, cols: int, paths: Paths) -> dict[str, set[str]]:
    """Find all paths in front of each tip."""
    grid = build_grid(rows, cols, paths)
    result = {name: set() for name in paths}
    for name, path in paths.items():
        (pr, pc), (r, c) = path[-2:]
        dr, dc = r - pr, c - pc
        r, c = r + dr, c + dc
        while 0 <= r < rows and 0 <= c < cols:
            occupant = grid[r][c]
            if occupant is not None:
                result[name].add(occupant)
            r, c = r + dr, c + dc
    return result


def solve(rows: int, cols: int, paths: Paths) -> Solution:
    """Remove all currently free paths, then repeat until no path can leave."""
    needs = blockers(rows, cols, paths)
    dependents = {name: [] for name in paths}
    for name, obstacles in needs.items():
        for obstacle in obstacles:
            dependents[obstacle].append(name)

    ready = [name for name in paths if not needs[name]]
    rounds = []
    while ready:
        rounds.append(sorted(ready))
        next_round = []
        for removed in ready:
            for name in dependents[removed]:
                needs[name].remove(removed)
                if not needs[name]:
                    next_round.append(name)
        ready = next_round

    return Solution(rounds, sorted(name for name in paths if needs[name]))


if __name__ == "__main__":
    example = {
        "A": [(1, 0), (0, 0), (0, 1)],
        "B": [(0, 3), (1, 3)],
        "C": [(3, 2), (3, 3), (3, 4)],
        "D": [(2, 4), (2, 5)],
    }
    print(solve(4, 6, example))
