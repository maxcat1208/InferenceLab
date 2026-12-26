import json
import unittest

from tool_replay import A, BLUE, CASES, GOLD, Call, Counts, Scenario, simulate


class ReplayTests(unittest.TestCase):
    def test_layer_counts(self):
        expected = {
            "transport": Counts(1, 2, 2, 2, 1, 1, 0, 0),
            "decoder": Counts(1, 1, 1, 2, 1, 1, 0, 0),
            "distinct": Counts(2, 2, 2, 2, 2, 0, 0, 0),
            "truncated": Counts(1, 1, 0, 0, 0, 0, 0, 1),
            "conflict": Counts(2, 2, 2, 2, 1, 0, 1, 0),
        }
        self.assertEqual(set(CASES), set(expected))
        for name, scene in CASES.items():
            with self.subTest(name=name):
                result = simulate(scene)
                self.assertEqual(result, expected[name])
                self.assertEqual(result.delivered, result.rejected + result.parsed)
                self.assertEqual(result.emitted, result.actions + result.replay + result.conflict)

    def test_all_two_fragment_splits_and_equivalent_json(self):
        body = json.dumps({"color": "blue"})
        for cut in range(len(body) + 1):
            equivalent = Call("A", (body[:cut], body[cut:]))
            result = simulate(Scenario((A, equivalent), (0, 1)))
            self.assertEqual((result.actions, result.replay), (1, 1))

    def test_rejected_input_does_not_reserve_id(self):
        for body in ("", "[]", "null", "{}", '{"color":"red"}',
                     '{"color":"blue","extra":0}', '{"color":"blue","color":"gold"}'):
            with self.subTest(body=body):
                scene = Scenario((Call("A", (body,)), A), (0, 1))
                self.assertEqual(simulate(scene), Counts(2, 2, 1, 1, 1, rejected=1))

    def test_finished_event_and_nonempty_id_required(self):
        for bad in (Call(" ", BLUE), Call("A", BLUE, finished=False)):
            self.assertEqual(simulate(Scenario((bad,), (0,))), Counts(1, 1, rejected=1))

    def test_conflict_does_not_overwrite_first_color(self):
        scene = Scenario((A, Call("A", GOLD)), (0, 1, 1, 0))
        self.assertEqual(simulate(scene), Counts(2, 4, 4, 4, 1, 1, 2, 0))

    def test_replay_across_distinct_calls(self):
        scene = Scenario((A, Call("B", BLUE)), (0, 1, 0, 1), 2)
        self.assertEqual(simulate(scene), Counts(2, 4, 4, 8, 2, 6))
        self.assertEqual(simulate(scene).actions, 2)  # New stream, new ID scope.

    def test_empty_and_invalid_schedules(self):
        self.assertEqual(simulate(Scenario((), ())), Counts(0))
        for bad in (Scenario((A,), (-1,)), Scenario((A,), (1,)), Scenario((A,), (0,), 0)):
            with self.assertRaises(ValueError):
                simulate(bad)


if __name__ == "__main__":
    unittest.main()
