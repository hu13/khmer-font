import tempfile
import unittest
from pathlib import Path

from PIL import Image

from clearance import check_edges, check_occupied_ink, clearance, occupied_ink, sample1_spaces, sample6_gaps, sample14_spaces


class ClearanceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.log = self.folder / "run0-.log"
        self.log.write_text("auto_rows=true height=12 baseline=5\nnatural=true cell_px=6 row_px=12\n")
        self.frame = Image.new("L", (336, 144), 44)
        for y in range(12):
            self.frame.paste(255, (30, y * 12 + 2, 48, y * 12 + 9))
        for page in range(4):
            self.frame.save(self.folder / f"run0-{page}.png")

    def test_occupied_neighbour(self):
        # A two-pixel vertical stroke at x=38 follows a six-cell word.
        # The word control deliberately reaches into the bar in the second run.
        for end in (36, 39):
            frame = Image.new("RGB", (336, 144), (32, 32, 32))
            for row in (0, 2):
                frame.paste("cyan", (38, 12 * row + 2, 40, 12 * row + 10))
            for row in (0, 1, 3):
                frame.paste("white", (1, 12 * row + 4, end, 12 * row + 8))
            for page in range(4):
                frame.save(self.folder / f"run0-{page}.png")
            report = occupied_ink(self.folder, 12)
            if end == 39:
                with self.assertRaisesRegex(ValueError, "neighbour changed"):
                    check_occupied_ink(report, sample6=False)
            else:
                check_occupied_ink(report, sample6=False)
            for result in report:
                self.assertEqual(result["shared_pixels"], 4 if end == 39 else 0)
                self.assertEqual(result["bar_changed"], end == 39)

    def test_occupied_spacing(self):
        control = dict(word=(0, 14, 126, 52), unpadded=(0, 14, 137, 52),
                       shared_pixels=0, bar_changed=False, composite_matches=True,
                       natural_gaps=[(30, 3), (60, 6), (81, 5), (103, 6)],
                       gaps=[(44, 16), (74, 4), (94, 6)])
        with self.assertRaisesRegex(ValueError, "Missing sample 6 gaps"):
            check_occupied_ink([control] * 4)
        control["gaps"] = [(28, 2), (55, 6), (75, 4), (95, 5)]
        check_occupied_ink([control] * 4)

    def test_short_phrase(self):
        images = Path(__file__).parent / "evidence"
        self.assertEqual(sample1_spaces(images / "short-reference.png", 25, 92, 345), [62, 24, 139])
        self.assertEqual(sample1_spaces(images / "short-18.png", 8, 84, 315), [63, 23, 139])
        with self.assertRaisesRegex(ValueError, "word, gap"):
            sample1_spaces(images / "short-before.png", 8, 84, 315)

    def test_single_word(self):
        images = Path(__file__).parent / "evidence"
        self.assertEqual(sample6_gaps(images / "short-reference.png", 352, 400), [2, 7, 4, 7])
        self.assertEqual(sample6_gaps(images / "short-18.png", 388, 464), [3, 6, 5, 6])
        with self.assertRaisesRegex(ValueError, "internal gaps"):
            sample6_gaps(images / "word-before.png", 388, 464)

    def test_word_spacing(self):
        images = Path(__file__).parent / "evidence"
        self.assertEqual(sample14_spaces(images / "harfbuzz-18.png", 108, 173), [28, 25])
        self.assertEqual(sample14_spaces(images / "auto-18.png", 84, 160), [29, 25])
        with self.assertRaisesRegex(ValueError, "word boundaries"):
            sample14_spaces(images / "auto-18-before.png", 101, 194)

    def test_scaled_edges_reject_crowded_word(self):
        check_edges(6, [(40, 3), (78, 11), (108, 7), (137, 10)], 24)
        with self.assertRaisesRegex(ValueError, "internal spacing"):
            check_edges(6, [(64, 25), (108, 7), (137, 10)], 24)
        with self.assertRaisesRegex(ValueError, "internal spacing"):
            check_edges(1, [(91, 59)], 32)

    def test_gap(self):
        self.assertEqual(clearance(self.folder, 0, 12)["minimum_gaps"], [5] * 4)

    def test_reject_boundary_contact(self):
        self.frame.putpixel((34, 12), 255)
        self.frame.save(self.folder / "run0-1.png")
        with self.assertRaisesRegex(ValueError, "touching edge"):
            clearance(self.folder, 0, 12)

    def test_reject_missing_rows(self):
        self.frame.crop((0, 0, 336, 132)).save(self.folder / "run0-0.png")
        with self.assertRaisesRegex(ValueError, "geometry"):
            clearance(self.folder, 0, 12)

    def test_reject_metric_change(self):
        self.log.write_text(self.log.read_text() + "auto_rows=true height=15 baseline=6\n")
        with self.assertRaisesRegex(ValueError, "stable"):
            clearance(self.folder, 0, 12)


if __name__ == "__main__":
    unittest.main()
