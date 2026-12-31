"""blender/ のうち、普通の Python で動く部品の試験。scipy と opencv が無い時は、その分を飛ばす"""
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'blender'))
import tone  # noqa: E402

has = lambda n: importlib.util.find_spec(n) is not None


class Parts(unittest.TestCase):
    def test_tone_keeps_dark(self):
        """0.76 より暗い所は変えない。明るい所は 1 を超えず、順番も入れかわらない"""
        x = np.linspace(0, 6, 400)[:, None, None] * np.ones(3); y = tone.shoulder(x); low = x[..., 0] <= .76
        self.assertTrue(np.array_equal(x[low], y[low])); self.assertLess(y.max(), 1); self.assertTrue((np.diff(y[:, 0, 0]) > 0).all())

    @unittest.skipUnless(has('cv2'), 'opencv が無い')
    def test_split_closes_the_gap(self):
        """つやと皮膚の色がちがう絵を、6回の直しで見本へ近づける。明るいつやの量も、本当の量に近づく
        （一面にうすく乗ったつやは、皮膚の色と見分けられないので、量らない）"""
        import split
        h, w = 160, 200; y, x = np.mgrid[:h, :w]; ball = lambda cx, cy, s: np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s))[..., None]
        base = np.array([.42, .24, .17]) * (1 + .15 * ball(60, 90, 40)); shine = .30 * ball(110, 70, 30) + .04; white = np.array([1.02, 1., .97])
        photo = (base + shine * white).astype('f4'); skin, gloss, ok = base * [.90, .97, 1.05], shine * .72, np.ones((h, w), bool); hot = shine[..., 0] > .15; off = lambda: np.abs(gloss - shine)[hot].mean(); gap, first = [], off()
        for _ in range(7):
            shot = skin + gloss * white; gap.append(np.abs(photo - shot).mean()); g, c = split.step(photo, shot.astype('f4'), skin.astype('f4'), ok); gloss = gloss * g[..., None]; skin = skin * c
        self.assertLess(gap[-1], gap[0] * .02, gap); self.assertLess(off(), first * .65)

    @unittest.skipUnless(has('scipy'), 'scipy が無い')
    def test_strands(self):
        """根もとは面の上にあり、毛先はそろわず、浮き毛が付く"""
        import demo_strands
        import strands
        S, N = demo_strands.surface(40, 170, .01, .17); P, thin = strands.comb(S, N, 4000); root = P[~thin][:, 0]; long = np.linalg.norm(np.diff(P[~thin], axis=1), axis=2).sum(1)
        self.assertTrue(np.isfinite(P).all()); self.assertEqual(P.shape[1:], (48, 3)); self.assertGreater(thin.sum(), 0)
        self.assertLess(np.linalg.norm(root[:, None] - S[0][None], axis=2).min(1).max(), .003); self.assertGreater(long.std(), .003)


if __name__ == '__main__': unittest.main()
