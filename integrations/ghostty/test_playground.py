from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import playground


class PlaygroundTest(unittest.TestCase):
    def test_reject_instrumented_or_stripped_go_binaries_before_signing(self):
        with TemporaryDirectory() as folder:
            exe = Path(folder) / "ghostty"
            for marker in (b"M2E_FRAME", b"M2E_GRID", b"M2E_SELECTION", b"M6_DYNAMIC",
                           b"runtime.goexit", b"\xff Go buildinf:"):
                with self.subTest(marker=marker):
                    exe.write_bytes(b"prefix" + marker + b"suffix")
                    with self.assertRaisesRegex(ValueError, "marker"):
                        playground.check_binary(exe)

    def test_reject_linked_archive_or_library(self):
        with TemporaryDirectory() as folder:
            exe = Path(folder) / "ghostty"
            exe.write_bytes(b"stub")
            for nm, libs in ((b"_crosscall2", b""), (b"", b"libkhmer.dylib")):
                with patch("subprocess.check_output", side_effect=[nm, libs]):
                    with self.assertRaisesRegex(ValueError, "Go library"):
                        playground.check_binary(exe)

    def test_theme_names_match_archive_utility_before_signing(self):
        with TemporaryDirectory() as folder:
            themes = Path(folder)
            (themes / "De Amaral — Nébula 8").write_bytes(b"theme")
            (themes / "Plain").touch()
            playground.normalize_themes(themes)
            playground.normalize_themes(themes)
            files = {p.name: p.read_bytes() for p in themes.iterdir()}
            self.assertEqual(files, {"De Amaral — Ne\u0301bula 8": b"theme", "Plain": b""})

    def test_balanced_uses_the_same_height_as_the_background_fixture(self):
        base = playground.config_bytes()
        self.assertNotIn(b"adjust-cell-height", base)
        self.assertEqual(playground.config_bytes(True), base + b"\nadjust-cell-height = 20%\n")
        with patch.object(playground, "compact", return_value=False):
            with self.assertRaisesRegex(ValueError, "KHMER_GRID=stock"):
                playground.bundle_id(None, True)

    def test_balanced_default_is_scoped_to_stock_grid_playground(self):
        with TemporaryDirectory() as folder:
            host = Path(folder)
            font = host / "src/font"
            (font / "shaper").mkdir(parents=True)
            grid = font / "SharedGrid.zig"
            grid.write_text("")
            self.assertFalse(playground.select_balanced(host))
            grid.write_text("// Khmer stock grid.")
            self.assertTrue(playground.select_balanced(host))
            self.assertTrue(playground.select_balanced(host, "--balanced"))
            self.assertFalse(playground.select_balanced(host, "--uniform"))
            (font / "shaper/khmer_overflow.zig").touch()
            self.assertFalse(playground.select_balanced(host))
            with self.assertRaises(ValueError):
                playground.select_balanced(host, "--balanced")
