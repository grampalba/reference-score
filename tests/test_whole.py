import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from refscore import whole as W  # noqa: E402

load = lambda n: np.asarray(Image.open(ROOT / f'samples/{n}.jpg').convert('RGB'))
low = lambda r: min(r['shape'], r['color'])


def shapes(move=0, tint=(.75, .2, .2), lost=False):
    """灰色の前に、赤い丸と青い四角。人物ではない絵"""
    y, x = np.mgrid[:300, :400]; a = np.full((300, 400, 3), .8); a[(y - 110) ** 2 + (x - 120 - move) ** 2 < 60 ** 2] = tint
    if not lost: a[170:270, 240:360] = (.15, .25, .7)
    return a


class Whole(unittest.TestCase):
    def test_same_is_100(self):
        """見本どうしなら、全部の場所が100点。場所をぜんぶ合わせると、絵全体になる"""
        a = load('ref') / 255; rows, *_ = W.measure(a, a)
        self.assertGreater(len(rows), 5); self.assertTrue(all(low(r) == 100 for r in rows)); self.assertAlmostEqual(sum(r['area'] for r in rows), 1)

    def test_better_picture_gets_more(self):
        a = load('ref') / 255; one, two = (W.mean(W.measure(a, load(n) / 255)[0]) for n in ('before', 'after')); self.assertGreater(two, one + 10)

    def test_plain_background_is_not_counted(self):
        a = np.ones((400, 400, 3)); a[120:280, 120:280] = .75, .2, .2; b = np.ones_like(a); b[120:280, 160:320] = .75, .2, .2
        small, *_ = W.measure(a, b); wide = lambda i: np.pad(i, [(200, 200), (200, 200), (0, 0)], constant_values=1.); big, *_ = W.measure(wide(a), wide(b))
        self.assertEqual([r['plain'] for r in small], [True, False]); self.assertLess(abs(W.mean(small) - W.mean(big)), 3)      # 余白を広げても、点は上がらない

    def test_only_the_changed_place_drops(self):
        """赤い丸だけを動かす・暗くする・青い四角を消す。変えた場所だけ、点が下がる"""
        a = shapes(); names = [r['name'] for r in W.measure(a, a)[0]]; self.assertEqual(len(names), 3); red = next(i for i, n in enumerate(names) if '赤' in n); blue = next(i for i, n in enumerate(names) if '青' in n)
        r = W.measure(a, shapes(move=12))[0]; self.assertLess(r[red]['shape'], 85); self.assertAlmostEqual(r[red]['left'], 12, delta=2); self.assertGreater(low(r[blue]), 98)
        r = W.measure(a, shapes(tint=(.6, .12, .12)))[0]; self.assertGreater(r[red]['shape'], 97); self.assertLess(r[red]['color'], 70); self.assertLess(r[red]['light'], -4); self.assertGreater(low(r[blue]), 98)
        r = W.measure(a, shapes(lost=True))[0]; self.assertLess(low(r[blue]), 10); self.assertGreater(low(r[red]), 98)

    @unittest.skipUnless(shutil.which('node'), 'node がない')
    def test_browser_gives_the_same(self):
        """ブラウザの計算（view/whole.js）と、同じ場所に分かれ、同じ点になる。2倍に広げた絵（縮めて測る）でも"""
        a, b = load('ref'), load('before'); big = lambda i: i[:501, :431].repeat(2, 0).repeat(2, 1)[:-1]
        for a, b in ((a, b), (big(a), big(b))):
            with tempfile.TemporaryDirectory() as d:
                for n, i in (('a', a), ('b', b)): np.dstack([i, np.full(i.shape[:2], 255, 'u1')]).tofile(f'{d}/{n}.bin')
                code = f"""const W=require({json.dumps(str(ROOT / 'view/whole.js'))}),f=require('fs'),r=n=>({{w:{a.shape[1]},h:{a.shape[0]},data:f.readFileSync({json.dumps(d)}+'/'+n+'.bin')}});
                const R=W.read(r('a')),m=W.measure(R,r('b'));console.log(JSON.stringify([m.rows,W.mean(m.rows)]))"""
                js, mean = json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True).stdout)
            rows, *_ = W.measure(a / 255, b / 255); self.assertEqual([r['name'] for r in rows], [r['name'] for r in js]); self.assertAlmostEqual(mean, W.mean(rows), places=5)
            for p, q in zip(rows, js):
                self.assertEqual(p['spot'], q['spot'])
                for k in ('area', 'shape', 'color', 'light', 'red', 'yellow', 'left', 'right', 'top', 'bottom'): self.assertEqual(p[k] is None, q[k] is None); p[k] is None or self.assertAlmostEqual(p[k], q[k], places=5, msg=(p['name'], k))


if __name__ == '__main__': unittest.main()
