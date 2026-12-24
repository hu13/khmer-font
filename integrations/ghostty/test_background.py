import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import background_check
import measure
import visual


class BackgroundTest(unittest.TestCase):
    def test_reject_regular_app_before_any_launch(self):
        with TemporaryDirectory() as tmp, patch.object(measure, "launch") as launch:
            folder = Path(tmp)
            ordinary = folder / "ordinary"
            special = folder / "special"
            ordinary.write_bytes(b"ordinary")
            special.write_bytes(b"fixture M2E_BACKGROUND_V2")
            with self.assertRaises(ValueError):
                background_check.run(special, ordinary, folder / "out")
            launch.assert_not_called()
            with self.assertRaises(ValueError):
                measure.check_presentation(special, False)

            special.write_bytes(b"M2E_BACKGROUND_V1")
            for background in (True, False):
                with self.assertRaises(ValueError):
                    measure.check_presentation(special, background)

    def test_approved_redraw_set(self):
        here = Path(__file__).resolve()
        refs = here.parent / "evidence/m6-redraw-macos-2x-8pt-v1"
        checks = here.parents[2] / "benchmarks/results/mapping-checks.json"
        expected = json.loads(checks.read_text())["redraw"]
        for mode in ("stock", "disabled", "shared"):
            for case in visual.WORKLOADS:
                path = refs / f"{mode}-{case}.png"
                visual.check_grid(path, case)
                size, digest = visual.pixels(path)
                self.assertEqual([list(size), digest], expected[path.name])

    def test_no_badge_or_activation(self):
        with TemporaryDirectory() as tmp, patch.object(visual.subprocess, "Popen") as popen, \
                patch.object(visual, "capture") as capture:
            folder = Path(tmp)
            (folder / "grid.ascii.ready").touch()
            app = popen.return_value.__enter__.return_value
            app.pid = 7
            app.wait.return_value = 0
            visual.run_window(["app"], {}, None, "helper", "title", folder / "grid.json",
                              "ascii", "stock", background=True)
            popen.assert_called_once()
            capture.assert_called_once_with("helper", 7, folder / "stock-ascii.png", True, 120)
