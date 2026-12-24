import unittest
from unittest.mock import patch

from ascii_probe import MODES, samples, stats, summarize


class PhaseTest(unittest.TestCase):
    def setUp(self):
        self.log = "".join(
            f"M2E_PHASE {65+i%2} 10 20\nM2E_REDRAW {65+i%2} 30 0 0 0\n"
            for i in range(60)
        )

    def test_repeated_markers_and_warmup(self):
        rows = samples(self.log[:self.log.index('M2E_PHASE 66')] + self.log, 'runtime')
        self.assertEqual(len(rows), 60)
        rows[:5] = [[100, 200, 300]] * 5
        self.assertEqual(stats(rows), [[10, 10], [20, 20], [30, 30]])

    def test_missing_or_invalid_data(self):
        for invalid in (
            self.log.replace("10 20", "10 19", 1),
            self.log.replace("30 0", "30 1", 1),
            self.log.replace("M2E_PHASE", "missing", 1),
            self.log.replace("66", "65"),
        ):
            with self.assertRaises(ValueError):
                samples(invalid, 'disabled')
        with self.assertRaises(ValueError):
            samples(self.log, "shared")
        self.assertEqual(len(samples("M2E_GRID\n" + self.log, "shared")), 60)

    @patch("builtins.print")
    def test_paired_summary(self, output):
        report = {}
        for index in range(10):
            trial = {}
            for mode in MODES:
                value = 105 if mode == "shared" else 100
                rows = [[value, value, 2 * value]] * 60
                trial[mode] = dict(frames=rows, stats=stats(rows))
            report[index] = trial
        summarize(report)
        self.assertIn("+5.00% vs disabled, 0/10 above 5%", output.call_args.args[0])
        report[0]["stock"]["stats"][0][1] += 1
        with self.assertRaises(ValueError):
            summarize(report)
        del report[0]
        with self.assertRaises(ValueError):
            summarize(report)
