import tempfile
import unittest
from pathlib import Path

from PIL import Image

from clearance import clearance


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
