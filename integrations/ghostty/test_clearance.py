import tempfile
import unittest
from pathlib import Path

from PIL import Image

from clearance import check_edges, clearance, sample1_spaces, sample6_gaps, sample14_spaces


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
