"""Generate solvable grids by inserting paths in reverse removal order."""

from random import Random

from solver import Cell

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
Path = list[Cell]


def _grow(rows: int, cols: int, count: int, max_length: int, rng: Random) -> list[Path]:
    used = set()
    paths = []
    for index in range(count):
        # Keep at least two cells for every remaining arrow.
        budget = rows * cols - len(used) - 2 * (count - index - 1)
        for _ in range(100):
            r, c = rng.randrange(rows), rng.randrange(cols)
            dr, dc = rng.choice(DIRECTIONS)
            back = r - dr, c - dc
            if not (0 <= back[0] < rows and 0 <= back[1] < cols):
                continue
            if (r, c) in used or back in used:
                continue

            ray = set()
            y, x = r + dr, c + dc
            while 0 <= y < rows and 0 <= x < cols:
                ray.add((y, x))
                y, x = y + dr, x + dc
            if not used.isdisjoint(ray):
                continue

            # Grow from head to tail. A bend must never cross its own exit.
            path = [(r, c), back]
            used.update(path)
            length = rng.randint(2, min(budget, max_length))
            while len(path) < length:
                y, x = path[-1]
                choices = [(y + a, x + b) for a, b in DIRECTIONS
                           if 0 <= y + a < rows and 0 <= x + b < cols
                           and (y + a, x + b) not in used
                           and (y + a, x + b) not in ray]
                if not choices:
                    break
                path.append(rng.choice(choices))
                used.add(path[-1])
            paths.append(path[::-1])
            break
        else:
            break
    return paths


def _pairs(rows: int, cols: int, count: int, rng: Random) -> list[Path]:
    """Guaranteed packing for dense requests, including odd or narrow boards."""
    transpose = rng.choice((True, False))
    if transpose:
        rows, cols = cols, rows
    paths = []
    for r in range(rows):
        right = rng.choice((True, False))
        for c in range(0, cols - 1, 2):
            path = [(r, c), (r, c + 1)]
            paths.append(path if right else path[::-1])
    # An unpaired final column can exit vertically before horizontal rows.
    if cols % 2:
        paths.extend([(r, cols - 1), (r + 1, cols - 1)]
                     for r in range(0, rows - 1, 2))
    if transpose:
        paths = [[(c, r) for r, c in path] for path in paths]
    return rng.sample(paths, count)


def generate(rows: int, cols: int, count: int, *, seed: int, max_length: int = 7) -> dict[str, Path]:
    """Return exactly count paths. IDs are shuffled so they do not give away the order."""
    if any(type(n) is not int for n in (rows, cols, count, max_length, seed)):
        raise ValueError("Dimensions, count, seed and maximum length must be integers")
    if rows < 1 or cols < 1 or not 1 <= count <= rows * cols // 2 or max_length < 2:
        raise ValueError("Use positive dimensions, 1 <= count <= rows*cols//2 and max_length >= 2")
    rng = Random(seed)
    for _ in range(4):
        paths = _grow(rows, cols, count, max_length, rng)
        if len(paths) == count:
            break
    else:
        paths = _pairs(rows, cols, count, rng)
    rng.shuffle(paths)
    width = len(str(count))
    return {f"{i:0{width}d}": path for i, path in enumerate(paths, 1)}
