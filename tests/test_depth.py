"""python3 -m unittest discover -s tests   奥行きの計算だけを確かめる（AI の部品は要らない）"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from refscore import depth as D  # noqa: E402


class Depth(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[:200, :200]; self.A = np.zeros((100, 100), int); self.A[20:, 20:80] = 1; self.A[30:50, 35:65] = 2; self.rows = [dict(id=0, name='背景', plain=True), dict(id=1, name='体'), dict(id=2, name='顔')]; big = self.A.repeat(2, 0).repeat(2, 1)
        self.big, self.ref = big, np.where(big > 0, 5 + y / 100 - ((x - 100) / 100) ** 2, 0.)

    def find(self, now): return D.compare(self.ref, now, self.A, self.A, 2, self.rows)

    def test_scale_and_offset_do_not_matter(self): found, _, mean = self.find(self.ref * 3 + 7); self.assertEqual(found, []); self.assertLess(mean, .1)

    def test_tells_which_part_and_which_way(self):
        for step, word in ((-.6, '奥へ'), (.6, '手前に')):
            found, e, _ = self.find((self.ref + step * (self.big == 2)) * 2 + 1); self.assertEqual([s['name'] for s in found], ['顔']); self.assertIn(word, D.words(found[0])); self.assertEqual(np.sign(e[80, 100]), np.sign(step))


if __name__ == '__main__': unittest.main()
