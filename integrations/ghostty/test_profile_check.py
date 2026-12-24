import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from profile_check import validate, verify


class DisplayProfileTest(unittest.TestCase):
    def test_require_reversible_mapping(self):
        a, b, c = (1, 1, 1), (2, 1, 1), (3, 1, 1)
        for pairs in ([], [(a, c)], [(a, a), (a, b)], [(a, b), (c, b)]):
            with self.assertRaises(ValueError):
                validate(pairs)

    def test_reject_changed_positions_and_unknown_colors(self):
        a, b = (40, 44, 52), (41, 44, 51)
        white = (255, 255, 255)
        palette = validate([(b, a), (white, white)])
        expected = [[2, 1], hashlib.sha256(bytes(a + white)).hexdigest()]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "frame.png"
            for pixels, error in [([b, white], None), ([white, b], ValueError), ([a, white], KeyError)]:
                im = Image.new("RGB", (2, 1))
                im.putdata(pixels)
                im.save(path, icc_profile=b"display")
                if error:
                    with self.assertRaises(error):
                        verify(path, expected, palette)
                else:
                    verify(path, expected, palette)
