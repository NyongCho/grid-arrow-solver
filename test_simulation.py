from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from generator import generate
from simulate import Board, generated, load, render, replay, save
from solver import Solution, solve


class GenerationTests(unittest.TestCase):
    def test_repeatable_generation(self):
        first = generate(8, 12, 14, seed=42)
        self.assertEqual(first, generate(8, 12, 14, seed=42))
        self.assertNotEqual(first, generate(8, 12, 14, seed=43))

    def test_small_dense_and_narrow(self):
        for rows, cols in [(1, 2), (9, 1), (1, 13), (3, 3), (6, 7), (7, 7), (12, 16)]:
            for count in {1, max(1, rows * cols // 6), rows * cols // 2}:
                for seed in range(5):
                    with self.subTest(rows=rows, cols=cols, count=count, seed=seed):
                        board, plan = generated(rows, cols, count, seed, 5)
                        self.assertEqual(len(board.paths), count)
                        self.assertTrue(all(2 <= len(p) <= 5 for p in board.paths.values()))
                        self.assertEqual(sum(map(len, plan.rounds)), count)
                        self.assertEqual(plan.blocked, [])

    def test_invalid_parameters(self):
        for args in [(1, 1, 1), (2, 2, 3), (2, 2, 0), (0, 2, 1), (-1, -2, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                generate(*args, seed=0)
        with self.assertRaises(ValueError):
            generate(2, 3, 1, seed=1, max_length=1)


class SimulationTests(unittest.TestCase):
    def test_replay_rejects_premature_removal_and_incomplete_plan(self):
        board = Board(1, 4, {"A": [(0, 0), (0, 1)], "B": [(0, 2), (0, 3)]})
        replay(board, Solution([["B"], ["A"]], []))
        for groups in [[["A"], ["B"]], [["B", "A"]], [["B", "B"]], [["B"]]]:
            with self.subTest(groups=groups), self.assertRaises(ValueError):
                replay(board, Solution(groups, []))
        self.assertEqual(render(board, {"B"}).split(), ["A", "A>", ".", "."])

    def test_replay_confirms_deadlock(self):
        board = Board(1, 4, {"A": [(0, 0), (0, 1)], "B": [(0, 3), (0, 2)]})
        plan = solve(*board)
        self.assertEqual(plan, Solution([], ["A", "B"]))
        replay(board, plan)

    def test_json_round_trip_and_no_overwrite(self):
        board, plan = generated(8, 12, 14, 42, 7)
        with TemporaryDirectory() as folder:
            file = Path(folder) / "board.json"
            save(board, file)
            self.assertEqual(load(file), board)
            self.assertEqual(solve(*load(file)), plan)
            with self.assertRaises(FileExistsError):
                save(board, file)
            file.write_text('{"rows":1,"cols":2,"paths":{"a":[[0,0],[0,2]]}}')
            with self.assertRaises(ValueError):
                load(file)


if __name__ == "__main__":
    unittest.main()
