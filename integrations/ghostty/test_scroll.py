import unittest

from scroll import COUNT, MODES, ORDER
from scroll_report import extract, stats


class PairedScrollTest(unittest.TestCase):
    def test_balanced_order(self):
        for position in zip(*ORDER):
            self.assertEqual([position.count(m) for m in MODES], [4, 4, 4])

    def test_phases_and_counters(self):
        row = [10, 20, 0, 0, 40, 0, 0, 0, 0]
        burst = [[50, 50] + row[2:]] * 4 + [row] * (COUNT - 4)
        self.assertEqual(stats(burst), [(10, 10), (20, 20), (30, 30)])
        for index in (2, 3, 4, 5, 6, 7, 8):
            changed = row.copy()
            changed[index] += 1
            with self.assertRaises(ValueError):
                stats([changed] + burst[1:])
        with self.assertRaises(ValueError):
            stats(burst[:-3] + [None] * 3)

    def test_match_write_and_marker(self):
        spans = [list(range(i * COUNT, (i + 1) * COUNT + 1)) for i in range(len(ORDER))]
        log = "M6_DYNAMIC 1 30 40 66 0 0 40 0 0 0 0\nM2E_PHASE 66 10 20\n"
        self.assertEqual(extract(log, spans)[0][:2], [None, [10, 20, 0, 0, 40, 0, 0, 0, 0]])
        self.assertIsNone(extract(log * 2, spans)[0][1])
        with self.assertRaises(ValueError):
            extract(log.replace("10 20", "9 20"), spans)

    def test_equal_height_control_keeps_original_ink(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from PIL import Image
        from scroll_report import check_pixels
        import visual

        with TemporaryDirectory() as tmp:
            original = Path(tmp) / "original.png"
            raised = Path(tmp) / "raised.png"
            a = Image.new("RGB", (800, 840))
            b = Image.new("RGB", (800, 1440))
            for row in range(40):
                a.putpixel((8, 21 * row + 2), (255, 255, 255))
                b.putpixel((8, 36 * row + 10), (255, 255, 255))
            a.save(original)
            b.save(raised)
            size, digest = visual.pixels(original)
            reference = [list(size), digest]
            check_pixels(raised, reference, True)
            for y in (0, 12, 35):
                b.putpixel((8, y), (255, 255, 255))
                b.save(raised)
                with self.assertRaises(ValueError):
                    check_pixels(raised, reference, True)
                b.putpixel((8, y), (0, 0, 0))

    def test_reject_concurrent_or_reordered_bursts(self):
        from scroll_report import check_order

        spans = {mode: [] for mode in MODES}
        start = 1
        for order in ORDER:
            for mode in order:
                spans[mode].append([start, start + 1])
                start += 2
        check_order(spans)
        spans["disabled"][0][0] = 2
        with self.assertRaises(ValueError):
            check_order(spans)
