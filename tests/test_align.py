"""python3 -m unittest discover -s tests"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from refscore import align as A  # noqa: E402
from score import picture, run  # noqa: E402

REF, NOW = ROOT / 'samples/ref.jpg', ROOT / 'samples/after.jpg'


class Align(unittest.TestCase):
    def test_same_picture_is_not_off(self):
        a = picture(REF); d = A.find(a, a); self.assertFalse(d['off']); self.assertEqual((d['scale'], d['x'], d['y']), (1, 0, 0)); self.assertTrue(np.array_equal(np.asarray(A.frame(a, a.size)), np.asarray(a)))

    def test_finds_the_shift_and_puts_it_back(self):
        a = picture(REF); moved = A.frame(picture(NOW), a.size, 1 / 1.04, 24 / 1.04, -16 / 1.04)      # 大きさ1.04倍、左へ24、下へ16
        base = A.find(a, picture(NOW)); d = A.find(a, moved); self.assertTrue(d['off']); self.assertAlmostEqual(d['scale'] / base['scale'], 1.04, delta=.006); self.assertAlmostEqual(d['x'] - base['x'], -24, delta=2); self.assertAlmostEqual(d['y'] - base['y'], 16, delta=2)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'moved.png'; moved.save(p); point = lambda *k: __import__('refscore.whole', fromlist=['mean']).mean([dict(r, id=0) for r in run(*k)[0]])
            good, bad, back = point([(REF, NOW)], True), point([(REF, p)]), point([(REF, p)], True); self.assertGreater(good, bad + 10); self.assertAlmostEqual(good, back, delta=2)
            out = subprocess.run([sys.executable, 'score.py', str(REF), str(p), '--out', t + '/r'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout; self.assertIn('絵全体が見本からずれている', out)


if __name__ == '__main__': unittest.main()
