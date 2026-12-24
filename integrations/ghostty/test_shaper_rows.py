import contextlib
import io
import unittest

import shaper_rows as bench


class ShaperRowsTest(unittest.TestCase):
    def test_fixed_workloads(self):
        for text, row in bench.ROWS.items():
            data = bench.corpus(row)
            self.assertTrue(data.startswith(b"\x1b[?2027h\x1b[?7l"))
            self.assertEqual(data[13:].decode().split("\r\n"), [row] * 40)
            self.assertEqual(len(row.replace(bench.WORD, "123456")), 120)
            self.assertEqual(row.isascii(), text == "ascii")

    def test_preflight_requires_native_khmer_only_when_enabled(self):
        for mode in bench.MODES:
            for text in bench.ROWS:
                lines = 0 if text == "ascii" else 40
                active = lines if mode == "enabled" else 0
                fields = [40, lines, active, 400, 80, 8, 16]
                bench.check_probe(fields, mode, text)
                for i in range(7):
                    bad = fields.copy()
                    bad[i] = 0 if fields[i] else 40
                    with self.assertRaises(ValueError):
                        bench.check_probe(bad, mode, text)

    def test_width_control_rejects_clipping_and_short_rows(self):
        full = [40, 40, 0, 6400, 40, 6, 16]
        clipped = [40, 40, 0, 6360, 40, 6, 16]
        bench.check_width(full, full, clipped)
        with self.assertRaises(ValueError):
            bench.check_width(clipped, full, clipped)
        with self.assertRaises(ValueError):
            bench.check_width(full, full, full)

    def test_balanced_reduction(self):
        trials = [{a + "-" + t: {m: [100 + i, 200] for m in order} for a, t in bench.CASES}
                  for i, order in enumerate(bench.ORDER)]
        data = dict(iterations=1, binaries=dict(disabled="x", enabled="x"),
                    trials=trials, warmups=[{}, {}])
        with contextlib.redirect_stdout(io.StringIO()) as output:
            bench.report(data)
            self.assertEqual(len(output.getvalue().splitlines()), 19)
            trials.reverse()
            with self.assertRaises(ValueError):
                bench.report(data)
