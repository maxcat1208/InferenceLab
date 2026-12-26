import unittest
from collections import Counter

from demo import EXAMPLE, Request, simulate


class ScheduleTest(unittest.TestCase):
    def test_interleaving(self):
        events = list(simulate(EXAMPLE))
        self.assertEqual([e.name for e in events[:4]],
                         ["document", "function", "answer", "function"])
        self.assertEqual([e.tokens for e in events
                          if e.name == "document" and e.phase == "prefill"],
                         [2048, 2048, 904])
        self.assertLess(next(e.tick for e in events if e.name == "answer"),
                        max(e.tick for e in events if e.name == "document" and e.phase == "prefill"))

    def test_work_conservation_and_readiness(self):
        for chunk in (256, 2048, 8192):
            totals = Counter()
            by_name = {r.name: r for r in EXAMPLE}
            for e in simulate(EXAMPLE, chunk):
                self.assertGreaterEqual(e.tick, by_name[e.name].ready_at)
                self.assertEqual(e.draft, "DFlash2" if e.name == "function" else "MTP")
                totals[e.name, e.phase] += e.tokens
            for r in EXAMPLE:
                self.assertEqual(totals[r.name, "prefill"], r.prompt)
                self.assertEqual(totals[r.name, "decode"], r.output)

    def test_idle_and_rejection(self):
        self.assertEqual(list(simulate([])), [])
        events = list(simulate([Request("late", "code", 0, 1, 7)]))
        self.assertEqual([e.tick for e in events], [7])
        with self.assertRaises(ValueError):
            list(simulate(EXAMPLE, 0))
        with self.assertRaises(ValueError):
            list(simulate([EXAMPLE[0], EXAMPLE[0]]))


if __name__ == "__main__":
    unittest.main()
