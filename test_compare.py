import unittest
from collections import Counter

from compare import experiment, workload
from demo import simulate


class PhaseTests(unittest.TestCase):
    def test_two_queued_phases(self):
        control, separate = experiment()
        self.assertEqual(Counter(e.name for e in control),
                         {"text-prompt": 8, "code-reply": 8})
        self.assertEqual(Counter(e.name for e in separate),
                         {r.name: 4 for r in workload(8, 2048)})

    def test_window_and_total_work(self):
        for chunks in (2, 3, 8, 17, 100):
            for size in (1, 512, 2048):
                jobs = workload(chunks, size)
                _, separate = experiment(chunks, size)
                self.assertEqual({e.name for e in separate[:4]}, {r.name for r in jobs})
                for mode in (False, True):
                    totals = Counter()
                    for event in simulate(jobs, chunk=size, per_draft=mode):
                        totals[event.name] += event.tokens
                    self.assertEqual(totals, {r.name: r.prompt + r.output for r in jobs})

    def test_single_drafter_has_no_cross_draft_interference(self):
        jobs = [r for r in workload(8, 2048) if r.kind == "code"]
        self.assertEqual(list(simulate(jobs)), list(simulate(jobs, per_draft=False)))


if __name__ == "__main__":
    unittest.main()
