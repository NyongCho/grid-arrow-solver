import unittest

from solver import Solution, blockers, solve


class SolverTests(unittest.TestCase):
    def test_bent_path_and_independent_exits(self):
        paths = {
            "A": [(1, 0), (0, 0), (0, 1)],
            "B": [(0, 3), (1, 3)],
            "C": [(3, 2), (3, 3), (3, 4)],
            "D": [(2, 4), (2, 5)],
        }
        self.assertEqual(solve(4, 6, paths), Solution([["C", "D"], ["B"], ["A"]], []))

    def test_all_obstacles_count_but_each_only_once(self):
        paths = {
            "A": [(0, 0), (0, 1)],
            "B": [(0, 2), (0, 3)],
            "C": [(0, 4), (0, 5)],
        }
        self.assertEqual(blockers(1, 6, paths)["A"], {"B", "C"})
        self.assertEqual(solve(1, 6, paths).rounds, [["C"], ["B"], ["A"]])

    def test_cycle_also_blocks_its_dependents(self):
        paths = {
            "A": [(0, 0), (0, 1)],
            "B": [(0, 2), (0, 3)],
            "C": [(0, 5), (0, 4)],
            "D": [(1, 1), (1, 0)],
        }
        self.assertEqual(solve(2, 6, paths), Solution([["D"]], ["A", "B", "C"]))

    def test_own_body_can_block_tip(self):
        path = [(0, 2), (1, 2), (1, 1), (1, 0), (0, 0), (0, 1)]
        self.assertEqual(solve(2, 3, {"A": path}), Solution([], ["A"]))

    def test_empty_grid(self):
        self.assertEqual(solve(2, 3, {}), Solution([], []))

    def test_invalid_paths(self):
        for path in ([], [(0, 0)], [(0, 0), (1, 1)], [(0, 0), (0, 2)],
                     [(0, 0), (-1, 0)], [(0, 0), (0, 1), (0, 0)]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                solve(2, 3, {"A": path})
        with self.assertRaises(ValueError):
            solve(2, 2, {"A": [(0, 0), (0, 1)], "B": [(1, 0), (0, 0)]})


if __name__ == "__main__":
    unittest.main()
