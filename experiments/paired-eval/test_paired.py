import io
import unittest
from itertools import product

from paired import HERE, compare, read_run


class PairedTests(unittest.TestCase):
    def test_example_uses_ids_even_when_rows_move(self):
        with (HERE / "a.csv").open() as a, (HERE / "b.csv").open() as b:
            result = compare(read_run(a), read_run(b))
        self.assertEqual(result.gained, ("Q5", "Q6"))
        self.assertEqual(result.lost, ("Q3", "Q4"))
        self.assertEqual((result.correct_both, result.wrong_both), (2, 2))
        self.assertEqual((result.flip_rate, result.delta), (0.5, 0))

    def test_every_pair_of_four_item_runs(self):
        for pair in product((0, 1), repeat=8):
            a = dict(zip("abcd", pair[:4]))
            b = dict(zip("abcd", pair[4:]))
            result = compare(a, b)
            reverse = compare(b, a)
            self.assertEqual(result.total, 4)
            self.assertEqual(result.delta, (sum(b.values()) - sum(a.values())) / 4)
            self.assertEqual(result.flip_rate, sum(a[k] != b[k] for k in a) / 4)
            self.assertEqual(reverse.gained, result.lost)
            self.assertEqual(reverse.lost, result.gained)
            self.assertEqual(reverse.delta, -result.delta)

    def test_malformed_inputs(self):
        for sample in ("", "item_id,correct\n", "name,pass\nA,0\n",
                       "item_id,correct\n,0\n", "item_id,correct\nA,1\n A ,0\n",
                       "item_id,correct\nA,0.5\n", "item_id,correct\nA,1,x\n"):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                read_run(io.StringIO(sample))

    def test_missing_items(self):
        for a, b in (({}, {}), ({"a": 0}, {"b": 0}), ({"a": 1, "b": 0}, {"a": 1})):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                compare(a, b)

    def test_invalid_score(self):
        with self.assertRaises(ValueError):
            compare({"x": 1}, {"x": 2})


if __name__ == "__main__":
    unittest.main()
