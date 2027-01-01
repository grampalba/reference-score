import importlib.util
import unittest
import numpy as np
from refscore import face


class FaceTests(unittest.TestCase):
    def setUp(self):
        self.image = np.ones((240, 240, 3))
        self.pupils = (70, 80, 170, 80)

    def test_bad_anchors(self):
        for anchors in [(70, 80, 70, 80), (170, 80, 70, 80), (1, 0, 290, 0)]:
            with self.assertRaises(ValueError):
                face.regions(self.image.shape, anchors)

    def test_mirrored_inner_corners(self):
        boxes = face.regions(self.image.shape, self.pupils)
        self.assertGreater(boxes["左目頭"][0], 70)
        self.assertLess(boxes["右目頭"][2], 170)
        self.assertTrue(
            all(
                0 <= x < r <= 240 and 0 <= y < b <= 240 for x, y, r, b in boxes.values()
            )
        )

    def test_clipped_chin_is_not_scored(self):
        self.assertNotIn("顎", face.regions((120, 240, 3), self.pupils))

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional OpenCV")
    def test_opencv(self):
        shot = self.image.copy()
        shot[70:74, 85:90] = 0
        result, images = face.compare(self.image, shot, self.pupils)
        self.assertEqual(result["regions"]["左目頭"]["dark_delta_px"], 20)
        self.assertEqual(result["regions"]["右目頭"]["dark_delta_px"], 0)
        self.assertIn("overlay", images)
        self.assertIn("eyes", images)

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional OpenCV")
    def test_cli_report(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        import tempfile
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref = root / "見本.png"
            im = Image.new("RGB", (240, 240), "white")
            draw = ImageDraw.Draw(im)
            for x in (70, 170):
                draw.ellipse((x - 20, 70, x + 20, 90), fill="brown")
            im.save(ref)
            out = root / "result"
            cmd = [
                sys.executable,
                "-X",
                "utf8",
                str(Path(__file__).resolve().parents[1] / "score.py"),
                str(ref),
                str(ref),
                "--face",
                *map(str, self.pupils),
                "--out",
                str(out),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
            metrics = json.loads((out / "face/metrics.json").read_text("utf-8"))
            self.assertFalse(metrics["review"])
            self.assertIn("右アイライン", metrics["regions"])
            self.assertIn(
                "data:image/png;base64,", (out / "index.html").read_text("utf-8")
            )
            self.assertTrue((out / "face/overlay.png").exists())
            rows = json.loads((out / "scores.json").read_text("utf-8"))["rows"]
            self.assertEqual(len(rows), len(metrics["regions"]))
            self.assertTrue(all(row["color"] == 100 for row in rows))

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional OpenCV")
    def test_brow_band(self):
        gray = np.full((40, 60), 210, dtype="uint8")
        box = (5, 10, 55, 30)
        self.assertIsNone(face.brow_band(gray, box, 30))
        gray[14:20] = 110
        self.assertEqual(
            face.brow_band(gray, box, 30), dict(x=30, top=14, bottom=19, height=6)
        )
        gray[22:24] = 110
        self.assertIsNone(face.brow_band(gray, box, 30))
