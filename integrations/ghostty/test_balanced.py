import unittest
from pathlib import Path
from unittest.mock import patch

from balanced_cache import STAGES, validate
from balanced_matrix import MODES, check_order, order
from balanced_redraw import counters, foreground_selection
from dynamic import OPS, TEXT
from visual import WORKLOADS


class BalancedMatrixTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch("balanced_redraw.measure.measure")
    def test_unreviewed_foreground_stops_before_launch(self, launch):
        with self.assertRaisesRegex(ValueError, "KHMER_APPROVED_IMAGES"):
            foreground_selection({"stock": "app"}, Path("output"))
        launch.assert_not_called()

    def test_interleaving(self):
        spans = {m: {t: {op: [] for op in OPS} for t in TEXT} for m in MODES}
        n = 1
        for text in TEXT:
            for op in OPS:
                for trial in range(10):
                    for mode in order(trial):
                        spans[mode][text][op].append([n, n+1])
                        n += 2
        check_order(spans)
        spans["disabled"]["ascii"]["scroll"][0][0] = 2
        with self.assertRaises(ValueError):
            check_order(spans)

    def test_cache_change_recovery(self):
        frame = [100, 40, 65, 0, 0, 1, 0, 0, 0, 0]
        cold = [100, 40, 65, 0, 0, 0, 1, 1, 1, 1]
        stages = {stage: dict(reload=[], first=[cold], repeat=[frame],
                              pixels=0 if stage.endswith("-back") or stage == "initial" else 1)
                  for stage in STAGES}
        validate({"shared": stages})
        for index in (4, 6, 7, 8, 9):
            frame[index] = 1
            with self.assertRaises(ValueError):
                validate({"shared": stages})
            frame[index] = 0
        stages["scale-back"]["pixels"] = 1
        with self.assertRaises(ValueError):
            validate({"shared": stages})

    def test_join_counters(self):
        measurements = {name: dict(frames=[[100, 0, 0, 0]] * 6) for name in WORKLOADS}
        logs = "".join(f"M6_DYNAMIC 1 100 40 {65+2*i+j%2} 0 0 40 0 0 0 0\n"
                       for i in range(4) for j in range(6))
        self.assertEqual(counters(logs, "stock", measurements)["dense"][-1], [0, 0, 40, 0])
        for bad in (logs.replace("100", "99", 1), logs.replace("40 0 0 0 0", "39 1 0 0 0"),
                    logs[:logs.rfind("M6_DYNAMIC")]):
            with self.assertRaises(ValueError):
                counters(bad, "stock", measurements)
