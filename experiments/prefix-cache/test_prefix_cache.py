import unittest
from itertools import product

from prefix_cache import PrefixCache, replay_cases


class PrefixTests(unittest.TestCase):
    def test_first_and_last_page_edits(self):
        rows = replay_cases("ABCD", ["ABCD", "ABCX", "XBCD"], 4)
        self.assertEqual([row.mask for row in rows], ["HHHH", "HHHM", "MMMM"])
        self.assertEqual(rows[1].evicted, ("ABCD",))
        self.assertEqual(rows[2].evicted, ("ABCD", "ABC", "AB", "A"))

    def test_independent_and_chained(self):
        queries = ["ABCX", "ABCD"]
        self.assertEqual([r.hits for r in replay_cases("ABCD", queries, 4)], [3, 4])
        rows = replay_cases("ABCD", queries, 4, chain=True)
        self.assertEqual([r.hits for r in rows], [3, 3])

    def test_revisit_changes_leaf_recency(self):
        requests = ["ABD", "ABC", "ABE", "ABD"]
        lru = replay_cases("ABC", requests, 4, "lru", chain=True)
        fifo = replay_cases("ABC", requests, 4, "fifo", chain=True)
        self.assertEqual(lru[2].evicted, ("ABD",))
        self.assertEqual(fifo[2].evicted, ("ABC",))
        self.assertEqual((lru[-1].hits, fifo[-1].hits), (2, 3))

    def test_cold_cache_repeated_labels_and_short_queries(self):
        cache = PrefixCache(4)
        self.assertEqual(cache.replay("AAAA").hits, 0)
        self.assertEqual(cache.replay("AA").hits, 2)
        self.assertEqual(cache.replay("AABA").hits, 2)
        self.assertEqual(set(cache.resident), {"A", "AA", "AAB", "AABA"})

    def test_request_longer_than_capacity(self):
        for capacity in range(5):
            with self.subTest(capacity=capacity):
                cache = PrefixCache(capacity)
                self.assertEqual(cache.replay("ABCD").hits, 0)
                self.assertEqual(cache.replay("ABCD").hits, capacity)
                self.assertEqual(len(cache.resident), capacity)

    def test_invalid_inputs_preserve_state(self):
        for capacity in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                PrefixCache(capacity)
        with self.assertRaises(ValueError):
            PrefixCache(3, "other")
        cache = PrefixCache(4)
        cache.replay("ABCD")
        before = cache.resident
        for request in ("", "abc", "AB 1", "A\n", "Ä", 9):
            with self.assertRaises(ValueError):
                cache.replay(request)
            self.assertEqual(cache.resident, before)

    def test_small_traces_obey_prefix_and_capacity_rules(self):
        requests = ["".join(p) for n in (1, 2, 3) for p in product("AB", repeat=n)]
        for policy, capacity in product(("fifo", "lru"), range(5)):
            for trace in product(requests, repeat=3):
                cache = PrefixCache(capacity, policy)
                for request in trace:
                    before = set(cache.resident)
                    path = [request[:i] for i in range(1, len(request) + 1)]
                    expected = next((i for i, p in enumerate(path) if p not in before),
                                    len(request))
                    row = cache.replay(request)
                    after = set(cache.resident)
                    self.assertEqual(row.hits, expected)
                    self.assertEqual(before - after, set(row.evicted))
                    self.assertLessEqual(len(after), capacity)
                    self.assertTrue(set(path[:capacity]) <= after)
                    self.assertTrue(all(len(p) == 1 or p[:-1] in after for p in after))


if __name__ == "__main__":
    unittest.main()
