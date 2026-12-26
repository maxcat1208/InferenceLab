import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from itertools import permutations, product

from topk import main, select


class TopKTieTests(unittest.TestCase):
    scores = (9, 7, 7, 2)
    forward = (0, 1, 2, 3)
    backward = (3, 2, 1, 0)

    def test_boundary_tie_changes_members(self):
        a = select(self.scores, self.forward, 2, tie="first")
        b = select(self.scores, self.backward, 2, tie="first")
        self.assertEqual((a, b), ((0, 1), (0, 2)))
        self.assertEqual([self.scores[i] for i in a], [self.scores[i] for i in b])
        values = (1, 2, 8, 4)
        self.assertEqual([sum(values[i] for i in ids) for ids in (a, b)], [3, 9])
        self.assertEqual(select(self.scores, self.backward, 2), a)

    def test_interior_tie_changes_order_only(self):
        a = select(self.scores, self.forward, 3, tie="first")
        b = select(self.scores, self.backward, 3, tie="first")
        self.assertEqual(set(a), set(b))
        self.assertNotEqual(a, b)
        self.assertEqual(select(self.scores, self.backward, 3), a)

    def test_post_sort_cannot_recover_excluded_item(self):
        picked = select(self.scores, self.backward, 2, tie="first")
        reranked = sorted(picked, key=lambda i: (-self.scores[i], i))
        self.assertNotEqual(tuple(reranked), select(self.scores, self.backward, 2))

    def test_exhaustive_four_item_scans(self):
        cases = 0
        for scores in product((-1, 0, 1), repeat=4):
            # Independent reference: visit each distinct score from high to low.
            reference = tuple(i for s in (1, 0, -1) for i in range(4) if scores[i] == s)
            for order in permutations(range(4)):
                for k in range(1, 5):
                    self.assertEqual(select(scores, order, k), reference[:k])
                    first = select(scores, order, k, tie="first")
                    self.assertEqual([scores[i] for i in first], sorted(scores, reverse=True)[:k])
                    cases += 1
        self.assertEqual(cases, 7776)

    def test_rejects_bad_k_or_scores(self):
        for k in (-1, 0, 5, 1.0, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                select(self.scores, self.forward, k)
        for scores in ((), (False,), (0.5,), (float("nan"),)):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                select(scores, list(range(len(scores))), 1)

    def test_rejects_bad_scan_or_rule(self):
        for scan in ((0, 1), (0, 1, 1, 3), (0, 1, 2, 4), (0, 1, 2, -1), (0, True, 2, 3)):
            with self.subTest(scan=scan), self.assertRaises(ValueError):
                select(self.scores, scan, 2)
        with self.assertRaises(ValueError):
            select(self.scores, self.forward, 2, tie="unknown")

    def test_cli_reversed_custom_scan(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main("--scores -3 -3 -5 --values 10 20 30 -k 1 --order 1 2 0".split())
        self.assertEqual([line.split("sum ")[-1] for line in output.getvalue().splitlines()],
                         ["20", "10", "10", "10"])

    def test_cli_reports_invalid_arguments_before_printing(self):
        for args in ("--scores 1 2", "--scores 0.1", "--order 0 1 1 2", "-k 0"):
            output = io.StringIO()
            with self.subTest(args=args), redirect_stderr(io.StringIO()), redirect_stdout(output):
                with self.assertRaises(SystemExit) as result:
                    main(args.split())
                self.assertEqual(result.exception.code, 2)
                self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
