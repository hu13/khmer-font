from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import update_probe


class UpdateProbeTest(unittest.TestCase):
    def test_instrument_once_and_check_anchors_before_writing(self):
        with TemporaryDirectory() as temp, patch.object(
            update_probe.subprocess, "check_output", return_value=update_probe.REV
        ):
            host = Path(temp)
            renderer = host / "src/renderer/generic.zig"
            renderer.parent.mkdir(parents=True)
            probe = host / "src/m2e.zig"
            original = '    rows = 0;\n    std.debug.print("M6_DYNAMIC'
            probe.write_text(original)
            renderer.write_text("""                state.lockDemand(global.io());
            self.terminal_state.endUpdate();
            for (
                0..,
                row_raws[0..row_len],
""")
            with self.assertRaises(ValueError):
                update_probe.prepare(host)
            self.assertEqual(probe.read_text(), original)
            with renderer.open("a") as f:
                f.write("            // Setup our cursor rendering information.")
            update_probe.prepare(host)
            self.assertEqual(renderer.read_text().count(".stamp("), 5)
            self.assertIn(r'M6_SPLIT {d} {d} {d} {d} {d} {d}\n', probe.read_text())
            with self.assertRaises(ValueError):
                update_probe.prepare(host)
