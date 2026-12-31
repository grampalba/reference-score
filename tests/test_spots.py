"""python3 -m unittest discover -s tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from refscore import spots as S  # noqa: E402
from refscore import whole as W  # noqa: E402


def scene(x=200, tint=(.2, .45, .2), extra=False):
    a = np.ones((400, 400, 3)); a[100:340, 60:340] = .93, .78, .68; a[150:200, x:x + 60] = tint
    if extra: a[280:310, 90:130] = .2, .3, .8
    return a


class Spots(unittest.TestCase):
    def find(self, a, b): rows, A, *_ = W.measure(a, a); return S.find(a, b, A, rows)[0]

    def test_same_picture_has_none(self): self.assertEqual(self.find(scene(), scene()), [])

    def test_points_at_the_changed_part(self):
        s, *rest = self.find(scene(), scene(tint=(.45, .7, .45))); self.assertEqual(rest, []); x0, y0, x1, y1 = s['box']; self.assertTrue(abs(x0 - 200) < 8 and abs(x1 - 260) < 8 and abs(y0 - 150) < 8 and abs(y1 - 200) < 8); self.assertIn('緑', s['near']); self.assertGreater(s['light'], 10)

    def test_finds_what_the_reference_does_not_have(self):
        s, *_ = self.find(scene(), scene(extra=True)); self.assertEqual((s['ref'], s['now']), ('肌色', '青')); self.assertEqual(S.words(s), '見本は肌色、いまは青')

    def test_lumps_joins_corners_and_keeps_gaps(self):
        z = np.array([[1, 0, 0, 1], [0, 1, 0, 1], [1, 0, 0, 0], [0, 0, 1, 1]], bool); L, n = S.lumps(z); self.assertEqual(n, 3); self.assertEqual(L[0, 0], L[2, 0]); self.assertNotEqual(L[0, 0], L[0, 3]); self.assertTrue(((L > 0) == z).all())

    def test_command_writes_them(self):
        with tempfile.TemporaryDirectory() as t:
            out = subprocess.run([sys.executable, 'score.py', 'samples/ref.jpg', 'samples/before.jpg', '--out', t], cwd=ROOT, capture_output=True, text=True, encoding='utf-8'); self.assertEqual(out.returncode, 0, out.stderr); self.assertIn('見本との色の差が大きい所', out.stdout)
            d = json.loads((Path(t) / 'scores.json').read_text('utf-8')); self.assertEqual([s['rank'] for s in d['spots']['ref']], list(range(1, len(d['spots']['ref']) + 1))); self.assertTrue((Path(t) / 'over/ref_差.jpg').exists())


if __name__ == '__main__': unittest.main()
