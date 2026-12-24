import unittest

import redraw_budget as budget


class RedrawBudgetTest(unittest.TestCase):
    def setUp(self):
        self.trials = {}
        for i in range(10):
            trial = self.trials[i] = {}
            for mode in budget.MODES:
                trial[mode] = {}
                for name in budget.WORKLOADS:
                    frames = [[1_000_000, 0, 0, 0] for _ in range(60)]
                    if mode == "shared" and name != "ascii":
                        frames[0] = [8_000_000, 1, 3, 3]
                    trial[mode][name] = dict(frames=frames)

    def test_excludes_cold_frames_and_checks_p95(self):
        self.assertFalse(budget.summarize(self.trials)["problems"])
        for trial in self.trials.values():
            for name, delay in [("ascii", 51_000), ("dense", 2_000_000)]:
                for frame in trial["shared"][name]["frames"][-3:]:
                    frame[0] += delay
        self.assertEqual(len(budget.summarize(self.trials)["problems"]), 3)

    def test_incomplete_or_misleading_samples(self):
        frames = self.trials[0]["shared"]["mixed"]["frames"]
        frames[8][1] = 1
        with self.assertRaisesRegex(ValueError, "warm"):
            budget.summarize(self.trials)
        frames[8][1] = 0
        frames[0][1] = 0
        with self.assertRaisesRegex(ValueError, "cold"):
            budget.summarize(self.trials)
        self.trials.pop(0)
        with self.assertRaisesRegex(ValueError, "ten"):
            budget.summarize(self.trials)
