"""Independent checks of the prefix and cost assumptions."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
import unittest

from speculative import evaluate, main, sweep


class SpeculativeTests(unittest.TestCase):
    def test_default(self):
        row = evaluate()
        self.assertAlmostEqual(row.committed, 3.3616)
        self.assertAlmostEqual(row.cost, 1.8)
        self.assertAlmostEqual(row.speedup, 3.3616 / 1.8)
        self.assertEqual(sweep()[1].length, 4)

    def test_no_draft_always_matches_baseline(self):
        for p, d, v, b in product((0, 100), (0, 100), (0, 100), (1, 32)):
            r = evaluate(0, p, d, v, b)
            self.assertEqual((r.committed, r.cost, r.speedup), (1, 1, 1))

    def test_first_rejection_ends_prefix(self):
        # Count complete sequences of fair coin flips, including unused suffixes.
        for k in range(9):
            counts = [outcomes.index(0) + 1 for outcomes in
                      (bits + (0,) for bits in product((0, 1), repeat=k))]
            self.assertEqual(evaluate(k, 50).committed, sum(counts) / len(counts))
            self.assertEqual(evaluate(k, 0).committed, 1)
            self.assertEqual(evaluate(k, 100).committed, k + 1)

    def test_rejection_does_not_refund_work(self):
        none, all_pass = (evaluate(4, p, 10, 20, 32) for p in (0, 100))
        self.assertEqual(none.cost, all_pass.cost)
        self.assertAlmostEqual(none.verify_cost, 4.9)
        self.assertAlmostEqual(none.draft_cost, 0.4)

    def test_higher_batch_can_reverse_gain(self):
        one, many = (evaluate(4, 90, 10, 20, b) for b in (1, 32))
        self.assertAlmostEqual(one.committed, 4.0951)
        self.assertEqual(one.committed, many.committed)
        self.assertGreater(one.speedup, 1)
        self.assertLess(many.speedup, 1)
        self.assertEqual(sweep(90, 10, 20, 32)[1].length, 0)

    def test_free_drafting_and_ties(self):
        self.assertEqual(sweep(90, 0, 0)[1].length, 8)
        self.assertEqual(sweep(0, 0, 0)[1].length, 0)
        self.assertEqual(sweep(100, 50, 50)[1].length, 0)

    def test_bounds_and_shortest_best(self):
        for p, d, v, b in product(range(0, 101, 5), (0, 10, 100), (0, 10, 100), (1, 8, 32)):
            rows, best = sweep(p, d, v, b)
            self.assertEqual(len(rows), 9)
            for r in rows:
                self.assertTrue(1 <= r.committed <= r.length + 1)
                self.assertGreaterEqual(r.cost, 1)
                self.assertLessEqual(r.speedup, best.speedup + 1e-12)
                if r.length < best.length:
                    self.assertLess(r.speedup, best.speedup)

    def test_invalid_arguments(self):
        for name, low, high in (("length", 0, 8), ("accept", 0, 100), ("draft", 0, 100),
                                ("verify", 0, 100), ("batch", 1, 32)):
            for value in (low - 1, high + 1, True, "2", 2.5, None):
                with self.assertRaises(ValueError):
                    evaluate(**{name: value})

    def test_command(self):
        out = StringIO()
        with redirect_stdout(out):
            main(["--accept", "90", "--verify", "20", "--batch", "32"])
        self.assertIn("Selected K=4 (0.773x)   Best K=0 (1.000x)", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["--length", "-1"])


if __name__ == "__main__":
    unittest.main()
