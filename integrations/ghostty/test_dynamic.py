import unittest

from dynamic import COUNT, OPS, TEXT
from dynamic_report import extract, summarize


def samples(rows):
    return [[[[100, rows, 65 + i % 2 if rows else 0, 0, 0, rows, 0, 0, 0, 0]]
             for i in range(COUNT)] for _ in range(10)]


class DynamicTest(unittest.TestCase):
    def test_balanced_rejects_unadjusted_grid(self):
        from dynamic import check_balanced_frame
        for width in (80, 160):
            check_balanced_frame((width * 10, 1000), width)
            with self.assertRaises(ValueError):
                check_balanced_frame((width * 10, 840), width)

    def test_one_batch_cannot_qualify_for_m6(self):
        from dynamic_report import summarize_batches
        trial = samples(40)[:1]
        with self.assertRaises(ValueError):
            summarize(trial, "shared", "dense", "scroll")
        self.assertEqual(summarize_batches(trial, "shared", "dense", "scroll")["missing"], 0)

    def test_boundary_and_extra_callbacks(self):
        spans = {text: {"initial": [0, 1], **{op: [list(range(1, COUNT + 2))]
                                            for op in OPS}} for text in TEXT}
        raw = "".join(f"M6_DYNAMIC {t} 100 0 0 0 0 0 0 0 0 0\n" for t in [0, 1, 1, 2])
        result = extract(raw, spans)["ascii"]
        self.assertEqual(len(result["initial"]), 1)
        self.assertEqual([len(s) for s in result["edit"][0][:3]], [2, 1, 0])

    def test_warm_and_cold(self):
        batches = samples(40)
        batches[0][0][0][3:7] = [2, 1, 39, 1]
        batches[0][0].append([10, 0, 0, 1, 0, 0, 0, 0, 0, 0])
        result = summarize(batches, "shared", "ascii", "scroll")
        self.assertEqual(result["alloc"], 3)
        self.assertEqual(result["row_alloc"], 1)
        self.assertEqual(result["hits"], 10 * COUNT * 40 - 1)
        self.assertEqual(result["p95_ns"], 100)
        batches[0][0][0][7] = 1
        with self.assertRaises(ValueError):
            summarize(batches, "shared", "ascii", "scroll")

    def test_reject_unobserved_or_incorrect_work(self):
        for rows, op in ((1, "scroll"), (40, "edit"), (1, "unchanged")):
            with self.assertRaises(ValueError):
                summarize(samples(rows), "stock", "mixed", op)
        batches = samples(0)
        batches[0][0] = []
        self.assertEqual(summarize(batches, "disabled", "dense", "unchanged")["missing"], 1)
        batches[0] = [[]] * COUNT
        with self.assertRaises(ValueError):
            summarize(batches, "disabled", "dense", "unchanged")

    def test_reject_extra_ascii_allocation(self):
        from dynamic_report import MODES, report

        data = {}
        for width in ("80", "160"):
            data[width] = {}
            for mode in MODES:
                data[width][mode] = {}
                for text in TEXT:
                    go = int(mode == "shared" and text != "ascii")
                    data[width][mode][text] = dict(
                        initial=[[500, 40, 66, 12, 12, 38, 2, go, go, go]],
                        scroll=samples(40), edit=samples(1), unchanged=samples(0))
        self.assertEqual(len(report(data)), 54)
        ascii_case = data["160"]["shared"]["ascii"]
        ascii_case["edit"][1][0][0][3:5] = [1, 1]
        with self.assertRaisesRegex(ValueError, "warm ASCII"):
            report(data)
        ascii_case["edit"][1][0][0][3:5] = [0, 0]
        ascii_case["initial"][0][3:5] = [13, 13]
        with self.assertRaisesRegex(ValueError, "initial ASCII"):
            report(data)

    def test_saved_hidden_cursor_evidence(self):
        from pathlib import Path
        from PIL import Image, ImageChops

        folder = Path(__file__).resolve().parent / "evidence/hidden-cursor"

        def rgb(name):
            with Image.open(folder / name) as image:
                return image.convert("RGB")

        baseline = rgb("../m6-redraw-macos-2x-8pt-v1/shared-mixed.png")
        candidate = rgb("candidate-120-mixed.png")
        self.assertEqual(ImageChops.difference(baseline, candidate).getbbox(),
                         (960, 1413, 1023, 1430))
        first = candidate.crop((0, 0, 1200, 36))
        for y in range(0, 1440, 36):
            row = candidate.crop((0, y, 1200, y + 36))
            self.assertIsNone(ImageChops.difference(first, row).getbbox())
