import unittest

from row_probe import instrument
from scroll import COUNT, ORDER
from scroll_report import extract, stats


class RowProbeTest(unittest.TestCase):
    def test_stock_and_specialized_sites(self):
        for call in ("next(self.alloc)", "nextForRow(self.alloc, khmer)"):
            code = ("            const before = counter.allocations;\n"
                    "            var run_iter = self.font_shaper.runIterator(run_iter_opts);\n"
                    + f"try run_iter.{call};\n" * 3
                    + "                        self.font_shaper_cache.get(run) orelse\n" * 2
                    + "                    const shaped_cells = shaper_cells orelse break :glyphs;")
            output = instrument(code)
            self.assertEqual(output.count("timing.iter_ns +="), 3)
            self.assertEqual(output.count("timing.lookup_ns +="), 2)
            self.assertEqual(output.count("timing.emit_ns +="), 1)
            with self.assertRaises(ValueError):
                instrument(code.replace(call, "missing", 1))

    def test_frame_join_and_sample_budget(self):
        spans = [list(range(i * COUNT, (i + 1) * COUNT + 1)) for i in range(len(ORDER))]
        sample = "M6_ROWS 1 8 60 20 10 25 128 560\n"
        frame = ("M6_SPLIT 1 2 3 5 8 100\n"
                 "M6_DYNAMIC 1 130 40 66 0 0 640 0 0 0 0\nM2E_PHASE 66 110 20\n")
        for bad in ("", sample * 2, sample.replace("ROWS 1", "ROWS 2")):
            with self.assertRaises(ValueError):
                extract(bad + frame, spans, split=True, sampled=True)
        row = extract(sample + frame, spans, split=True, sampled=True)[0][1]
        options = dict(mixed_width="80", split=True, sampled=True)
        self.assertEqual(stats([row] * COUNT, **options)[-5:],
                         [(v, v) for v in (60, 20, 10, 25, 5)])
        for i, value in enumerate((7, 93, 30, 0, 35, 127, 1)):
            invalid = row.copy()
            invalid[i - 7] = value
            with self.assertRaises(ValueError):
                stats([invalid] * COUNT, **options)
