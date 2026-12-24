import unittest

from fit_probe import instrument
from scroll import COUNT, ORDER
from scroll_report import extract, fitting_times, stats


class FitProbeTest(unittest.TestCase):
    def test_timing_scope_is_nested(self):
        anchor = '                    if (khmer and @hasField(shaderpkg.CellText, "fit_x") and run.khmer_natural and global.khmer.auto_rows) {'
        code = "defer timing.emit_ns += emitted;\n" + anchor
        output = instrument(code)
        self.assertLess(output.index("timing.emit_ns"), output.index("timing.fit_ns"))
        self.assertLess(output.index("timing.fit_ns"), output.index(anchor))
        with self.assertRaises(ValueError):
            instrument(output)

    def test_join_scopes_and_controls(self):
        stamps = [list(range(i * COUNT, (i + 1) * COUNT + 1)) for i in range(len(ORDER))]
        frame = ("M6_ROWS 1 8 60 20 10 25 128 600\n"
                 "M6_SPLIT 1 2 3 5 8 100\n"
                 "M6_DYNAMIC 1 130 40 66 0 0 640 0 0 0 0\nM2E_PHASE 66 110 20\n")
        header = "M6_FIT 1 4 384\n"
        for bad in ("", header * 2, header.replace("1 4", "2 4")):
            with self.assertRaises(ValueError):
                extract(bad + frame, stamps, split=True, sampled=True, fitting=True)
        row = extract(header + frame, stamps, split=True, sampled=True, fitting=True)[0][1]
        self.assertEqual(fitting_times(row, True), (4, 21))
        options = dict(mixed_width="80", split=True, sampled=True)
        stats([row] * COUNT, **options, fit_enabled=True)
        stats([row[:-2] + [0, 0]] * COUNT, **options, fit_enabled=False)
        for bad in ([26, 384], [4, 383], [0, 384], [0, 0]):
            with self.assertRaises(ValueError):
                stats([row[:-2] + bad] * COUNT, **options, fit_enabled=True)
        with self.assertRaises(ValueError):
            stats([row] * COUNT, **options, fit_enabled=False)
