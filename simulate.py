"""Generate, solve, replay and inspect a grid using the Python standard library."""

import argparse
import json
from pathlib import Path
from secrets import randbelow
from typing import NamedTuple

from generator import generate
from solver import Paths, Solution, build_grid, solve


class Board(NamedTuple):
    rows: int
    cols: int
    paths: Paths


def replay(board: Board, plan: Solution) -> None:
    """Independently check every round against the actual remaining cells."""
    grid = build_grid(*board)
    remaining = set(board.paths)

    def free(name):
        (y, x), (r, c) = board.paths[name][-2:]
        dr, dc = r - y, c - x
        while True:
            r, c = r + dr, c + dc
            if not (0 <= r < board.rows and 0 <= c < board.cols):
                return True
            if grid[r][c] is not None:
                return False

    for number, group in enumerate(plan.rounds, 1):
        ready = {name for name in remaining if free(name)}
        if not group or set(group) != ready or len(group) != len(ready):
            raise ValueError(f"Incorrect removal group at round {number}")
        for name in group:
            for r, c in board.paths[name]:
                grid[r][c] = None
            remaining.remove(name)
    if sorted(remaining) != plan.blocked or any(free(name) for name in remaining):
        raise ValueError("Incorrect final state")


def generated(rows, cols, count, seed, max_length):
    board = Board(rows, cols, generate(rows, cols, count, seed=seed, max_length=max_length))
    plan = solve(*board)
    replay(board, plan)
    if plan.blocked:
        raise ValueError("Generated board did not clear")
    return board, plan


def save(board: Board, file: Path) -> None:
    with file.open("x", encoding="utf-8") as output:
        json.dump(board._asdict(), output, ensure_ascii=False, indent=2)
        output.write("\n")


def load(file: Path) -> Board:
    data = json.loads(file.read_text(encoding="utf-8-sig"))
    try:
        rows, cols, paths = data["rows"], data["cols"], data["paths"]
        if not isinstance(paths, dict):
            raise ValueError("paths must be an object")
        board = Board(rows, cols, {k: [(r, c) for r, c in path] for k, path in paths.items()})
        build_grid(*board)
        return board
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid board in {file}: {error}") from error


def render(board: Board, removed: set[str]) -> str:
    width = max((len(key) for key in board.paths), default=1) + 1
    cells = [["." for _ in range(board.cols)] for _ in range(board.rows)]
    directions = {(0, 1): ">", (0, -1): "<", (1, 0): "v", (-1, 0): "^"}
    for name, path in board.paths.items():
        if name in removed:
            continue
        for r, c in path:
            cells[r][c] = name
        (y, x), (r, c) = path[-2:]
        cells[r][c] += directions[r - y, c - x]
    return "\n".join(" ".join(cell.ljust(width) for cell in row).rstrip() for row in cells)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=8)
    parser.add_argument("--cols", type=int, default=12)
    parser.add_argument("--count", type=int, default=14)
    parser.add_argument("--max-length", type=int, default=7)
    parser.add_argument("--seed", type=int, help="Reuse a particular random seed")
    parser.add_argument("--load", type=Path, help="Read a JSON board instead of generating one")
    parser.add_argument("--save", type=Path, help="Write the initial board to a new JSON file")
    parser.add_argument("--trace", action="store_true", help="Print the grid after each round")
    parser.add_argument("--view", action="store_true", help="Open the optional Tkinter viewer")
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else randbelow(2**31)
    try:
        if args.load:
            board = load(args.load)
            plan = solve(*board)
            replay(board, plan)
            seed = None
        else:
            board, plan = generated(args.rows, args.cols, args.count, seed, args.max_length)
        if args.save:
            save(board, args.save)
    except (ValueError, OSError) as error:
        parser.error(str(error))

    print(f"{board.rows} x {board.cols} | {len(board.paths)} arrows | "
          f"{len(plan.rounds)} rounds | {args.load or f'seed {seed}'}")
    removed = set()
    print(render(board, removed))
    for i, group in enumerate(plan.rounds, 1):
        removed.update(group)
        print(f"Round {i:2}  remove {', '.join(group)}  |  {len(board.paths) - len(removed)} left")
        if args.trace:
            print(render(board, removed))
    print("Blocked: " + ", ".join(plan.blocked) if plan.blocked else "Cleared (replay verified)")
    if args.view:
        try:
            import tkinter
            from viewer import show
        except ImportError:
            parser.error("Tkinter is unavailable. Run without --view for terminal output.")
        try:
            show(board, plan, seed, lambda s: generated(args.rows, args.cols, args.count, s, args.max_length))
        except tkinter.TclError as error:
            parser.error(f"Cannot display viewer: {error}")
    return int(bool(plan.blocked))


if __name__ == "__main__":
    raise SystemExit(main())
