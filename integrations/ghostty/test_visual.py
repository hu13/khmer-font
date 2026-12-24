import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from PIL import Image

import visual


class VisualGateTest(unittest.TestCase):
    modes = [("stock", None), ("shared", None)]

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "run"
        self.out.mkdir()
        self.refs = Path(tmp.name) / "approved"
        self.refs.mkdir()
        self.pending = self.out / "timings.pending.json"
        self.pending.write_text("{}")
        self.report = self.out / "report.json"
        env = patch.dict(os.environ, KHMER_APPROVED_IMAGES=str(self.refs))
        env.start()
        self.addCleanup(env.stop)
        for mode, _ in self.modes:
            frame = Image.new("RGB", (600, 400 if mode == "stock" else 600))
            for y in range(0, frame.height, frame.height // 40):
                frame.paste("white", (20, y + 1, 400, y + 7))
            for case in ("selection", *visual.WORKLOADS):
                path = self.out / f"{mode}-{case}.png"
                frame.save(path)
                (self.refs / path.name).write_bytes(path.read_bytes())

    def blocked(self):
        with self.assertRaises(SystemExit):
            visual.validate(self.out, self.modes, False)
        self.assertFalse(self.report.exists())
        self.assertTrue(self.pending.exists())
        self.assertTrue((self.out / "review.html").exists())
        return (self.out / "visual.json").read_text()

    def test_only_matching_captures_publish_timings(self):
        visual.validate(self.out, self.modes, False)
        self.assertTrue(self.report.exists())
        self.assertFalse(self.pending.exists())

    def test_no_approval_and_missing_reference(self):
        with patch.dict(os.environ, KHMER_APPROVED_IMAGES=""):
            self.assertIn("needs a reviewed reference", self.blocked())
        (self.refs / "stock-selection.png").unlink()
        self.assertIn("stock-selection.png needs", self.blocked())

    def test_reject_same_folder_and_changed_pixel(self):
        with patch.dict(os.environ, KHMER_APPROVED_IMAGES=str(self.out)):
            with self.assertRaises(ValueError):
                visual.validate(self.out, self.modes, False)
        path = self.out / "shared-dense.png"
        with Image.open(path) as frame:
            frame.putpixel((45, 5), (17, 17, 17))
            frame.save(path)
        self.assertIn("shared-dense.png differs", self.blocked())

    def test_reject_stale_ink_and_empty_row_even_if_approved(self):
        path = self.out / "shared-mixed.png"
        for box, color, reason in [((580, 0, 590, 10), "white", "Unexpected ink"),
                                   ((0, 0, 600, 15), "black", "Empty workload row")]:
            with Image.open(path) as frame:
                frame.paste(color, box)
                frame.save(path)
            (self.refs / path.name).write_bytes(path.read_bytes())
            self.assertIn(reason, self.blocked())

    def test_thumbnail_requires_two_fresh_full_frames(self):
        path = self.out / "shared-mixed.png"
        full = ((1200, 1440), "a")
        samples = [full, ValueError("thumbnail"), ((720, 863), "b"), full, full]
        with patch.object(visual.time, "sleep"), patch.object(
            visual.subprocess, "check_output", return_value="123"
        ), patch.object(visual.subprocess, "run", return_value=Mock(returncode=0)), patch.object(
            visual, "pixels", side_effect=samples
        ) as read:
            visual.capture("window", 1, path)
        self.assertEqual(read.call_count, 5)

    def test_shared_rows_require_clearance(self):
        path = self.out / "shared-dense.png"
        with Image.open(path) as frame:
            frame.paste("white", (20, 14, 25, 16))
            frame.save(path)
        with self.assertRaisesRegex(ValueError, "clear scanline"):
            visual.check_grid(path, "dense")

    def test_every_redraw_trial_required(self):
        with self.assertRaises(FileNotFoundError):
            visual.validate(self.out, self.modes, True)
        self.assertFalse(self.report.exists())


class RedrawReviewTest(unittest.TestCase):
    def test_every_trial_needs_approval(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            refs = folder / "refs"
            refs.mkdir()
            out = folder / "run"
            for i in range(10):
                (out / str(i)).mkdir(parents=True)
            (out / "timings.pending.json").write_text("{}")
            for name in visual.WORKLOADS:
                (refs / f"stock-{name}.png").touch()

            def digest(path):
                return (1200, 840), "changed" if path.parent.name == "9" else "approved"

            with patch.dict(os.environ, KHMER_APPROVED_IMAGES=str(refs)), patch.object(
                visual, "pixels", side_effect=digest
            ), patch.object(visual, "check_grid"), self.assertRaises(SystemExit):
                visual.validate(out, [("stock", None)], True, 10)
            self.assertIn("9/stock-mixed.png differs", (out / "visual.json").read_text())
            self.assertFalse((out / "report.json").exists())
