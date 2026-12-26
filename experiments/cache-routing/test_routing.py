"""Check the two-node cost model and CLI with the standard library."""
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction
from itertools import product
from unittest.mock import patch

from routing import Decision, Node, compare, main, ms


class CacheRoutingTests(unittest.TestCase):
    def test_warm_queue_loses(self):
        a, b = Node(120, 90, 100), Node(0, 0, 80)
        self.assertEqual((a.prefill, a.total), (1000, 13000))
        self.assertEqual((b.prefill, b.total), (8000, 8000))
        self.assertEqual(compare(a, b), Decision("B", 5000, 7000))

    def test_threshold_is_strict(self):
        b = Node(0, 0, 80)
        for wait, winner in [(69, "A"), (70, "tie"), (71, "B")]:
            result = compare(Node(wait, 90, 100), b)
            self.assertEqual(result, Decision(winner, abs(wait - 70) * 100, 7000))

    def test_negative_and_out_of_range_thresholds(self):
        a, b = Node(0, 0, 300), Node(0, 100, 300)
        self.assertEqual(compare(a, b), Decision("B", 30000, -30000))
        self.assertEqual(compare(b, Node(300, 0, 300)), Decision("A", 60000, 60000))

    def test_equal_zero_cost_and_full_reuse(self):
        self.assertEqual(compare(Node(0, 100, 100), Node(0, 0, 0)), Decision("tie", 0, 0))
        self.assertEqual(Node(25, 100, 100).total, 2500)

    def test_fractional_ms_are_exact(self):
        self.assertEqual(compare(Node(0, 99, 1), Node(0, 98, 1)), Decision("A", 1, 1))
        self.assertEqual(compare(Node(0, 30, 7), Node(0, 51, 10)), Decision("tie", 0, 0))
        self.assertEqual([ms(i) for i in (-1, 0, 10, 101)], ["-0.01", "0", "0.1", "1.01"])

    def test_fraction_reference_and_symmetry(self):
        nodes = [Node(*row) for row in product((0, 1, 70, 300), (0, 7, 50, 99, 100), (0, 3, 300))]
        costs = [n.queue_ms + n.cold_ms * (1 - Fraction(n.hit_pct, 100)) for n in nodes]
        for i, a in enumerate(nodes):
            for j, b in enumerate(nodes):
                result = compare(a, b)
                self.assertEqual(result.gap, 100 * abs(costs[i] - costs[j]))
                self.assertEqual(result.tie_queue_a, 100 * (costs[j] - costs[i] + a.queue_ms))
                self.assertEqual(result.winner, {1: "A", 0: "tie", -1: "B"}[
                    int(costs[i] < costs[j]) - int(costs[i] > costs[j])
                ])
                self.assertEqual(result.gap, compare(b, a).gap)

    def test_invalid_controls(self):
        for field, limit in enumerate((300, 100, 300)):
            for invalid in (-1, limit + 1, None, True, "0", 0.5):
                args = [0, 0, 0]
                args[field] = invalid
                with self.assertRaises(ValueError):
                    Node(*args)

    def test_cli(self):
        out = io.StringIO()
        with patch("sys.argv", ["routing.py", "--a", "20", "90", "100"]), redirect_stdout(out):
            main()
        self.assertIn("winner=A  gap=50 ms", out.getvalue())
        with patch("sys.argv", ["routing.py", "--b", "0", "101", "1"]), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                main()
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
