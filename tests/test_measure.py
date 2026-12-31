"""python3 -m unittest discover -s tests"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from refscore import measure as M  # noqa: E402

SKIN, GOLD, BACK = (.91, .75, .66), (.78, .60, .30), (.80, .82, .85)


def picture(x=60, tint=GOLD, seed=0, w=200, h=250):
    """背景の前に、肌の四角と、金色の束。わずかなざらつき"""
    a = np.empty((h, w, 3)); a[:] = BACK; a[40:220, 90:170] = SKIN; a[50:210, x:x + 40] = tint
    return np.clip(a + np.random.default_rng(seed).normal(0, .01, a.shape), 0, 1)


AREA = dict(name='束', points=[[30, 40], [150, 40], [150, 225], [30, 225]], part=['#c7994d'], other=['#e8bfa8', '#ccd1d9'], blur=6)


class Measure(unittest.TestCase):
    def test_same_is_100(self):
        a = picture(); r, _ = M.measure(a, a, AREA)
        self.assertEqual((r['shape'], r['color']), (100, 100)); self.assertEqual(M.advice(r), [])

    def test_moved_part(self):
        """幅40の束を10ずらすと、重なりは 30/50 = 60点。ふちのずれも10"""
        r, _ = M.measure(picture(), picture(70), AREA)
        self.assertAlmostEqual(r['shape'], 60, delta=2); self.assertAlmostEqual(r['left'], 10, delta=1); self.assertAlmostEqual(r['right'], 10, delta=1); self.assertAlmostEqual(r['top'], 0, delta=1)

    def test_darker_part(self):
        """形は同じで、暗くした束。形は満点に近く、色だけ下がる"""
        r, _ = M.measure(picture(), picture(tint=(.70, .53, .25)), AREA)
        self.assertGreater(r['shape'], 97); self.assertLess(r['color'], 85); self.assertLess(r['light'], -4); self.assertTrue(any('暗すぎる' in s for s in M.advice(r)))

    def test_lost_part(self):
        """いまの絵に束がない時は、0点"""
        a = picture(); b = a.copy(); b[50:210, 60:100] = BACK; r, _ = M.measure(a, b, dict(AREA, points=[[30, 40], [85, 40], [85, 225], [30, 225]]))
        self.assertEqual((r['shape'], r['color']), (0, 0))

    def test_whole_area(self):
        """部品の色を決めない時は、色だけを測る"""
        r, _ = M.measure(picture(), picture(), dict(name='全部', points=AREA['points'])); self.assertIsNone(r['shape']); self.assertEqual(r['color'], 100)

    def test_known_colors(self):
        self.assertTrue(np.allclose(M.hexes(['#ffffff', '#000000', '#ff0000']), [[100, 0, 0], [0, 0, 0], [53.24, 80.09, 67.20]], atol=.05))

    @unittest.skipUnless(shutil.which('node'), 'node がない')
    def test_browser_gives_the_same(self):
        """ブラウザの計算（view/core.js）と、同じ点になる"""
        a, b = (np.round(i * 255).astype('u1') for i in (picture(), picture(66, (.72, .57, .33), 1)))
        with tempfile.TemporaryDirectory() as d:
            for n, i in (('a', a), ('b', b)): np.dstack([i, np.full(i.shape[:2], 255, 'u1')]).tofile(f'{d}/{n}.bin')
            areas = [AREA, dict(AREA, blur=2.5, points=[[20.5, 30], [120, 10], [160.2, 200], [70, 249]]), dict(name='全部', points=AREA['points'])]
            code = f"""const C=require({json.dumps(str(ROOT / 'view/core.js'))}),f=require('fs'),r=n=>({{w:200,h:250,data:f.readFileSync({json.dumps(d)}+'/'+n+'.bin')}});
            console.log(JSON.stringify({json.dumps(areas)}.map(a=>{{const x=C.measure(r('a'),r('b'),a)[0];return [x,C.advice(x)]}})))"""
            js = json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True).stdout)
        for area, (r, words) in zip(areas, js):
            p, _ = M.measure(a / 255, b / 255, area)
            for k, v in p.items():
                if v is None: self.assertIsNone(r[k], k)
                else: self.assertAlmostEqual(v, r[k], places=6, msg=k)
            self.assertEqual(M.advice(p), words)


if __name__ == '__main__': unittest.main()
