# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""見本との差を「つや」と「皮膚の色」に分ける。普通の Python で動かす（numpy と opencv-python）。絵は全部、線形の色（float）"""
import cv2, numpy as np

lum = lambda x: x @ np.array([0.2126, 0.7152, 0.0722], 'f4')

def soft(x, ok, r):
    """使ってよい画素（ok）だけで、まわり r 画素をならす"""
    w = ok.astype('f4'); b = lambda a: cv2.GaussianBlur(a.astype('f4'), (0, 0), r)
    d = np.maximum(b(w), 1e-4)
    return b(x * w[..., None]) / d[..., None] if x.ndim == 3 else b(x * w) / d

def step(photo, shot, dull, ok, lo=0.6, hi=1.75):
    """photo：見本、shot：いまの絵、dull：つやを切った絵
    返すのは、つやの地図に掛ける倍率と、肌の色の絵に掛ける倍率"""
    now = np.maximum(shot - dull, 0); g0 = lum(now)
    hot = ok & (g0 > .05); c = now[hot].mean(0) if hot.any() else np.ones(3, 'f4'); c = c / lum(c)      # つやの色（白に近い）。つやがどこにもなければ、白とみなす

    # 見本の画素 ＝ a × まわりの皮膚の色合い r ＋ b × つやの色 c。b を最小二乗で解く
    r = soft(photo - soft(g0, ok, 60)[..., None] * c, ok, 60)
    r = r / np.maximum(lum(r), 1e-3)[..., None]
    rr, rc, cc = (r * r).sum(-1), (r * c).sum(-1), (c * c).sum()
    pr, pc = (photo * r).sum(-1), (photo * c).sum(-1)
    want = np.maximum((rr * pc - rc * pr) / np.maximum(rr * cc - rc * rc, 1e-5), 0)

    up = .85 * np.log(np.maximum(soft(want, ok, 12), 1e-3) / np.maximum(soft(g0, ok, 12), 1e-3))
    gloss = np.exp(np.clip(up, np.log(lo), np.log(hi)))         # つや：差の85%だけ、上限つき

    left = np.maximum(photo - now * gloss[..., None], .01)      # つやを引いた、皮膚の色
    d = np.log(np.maximum(soft(left, ok, 4.5), .01)) - np.log(np.maximum(soft(dull, ok, 4.5), .01))
    light = lum(d)[..., None]
    d = np.clip(light, -.26, .26) + np.clip(d - light, -.16, .16)   # 明るさと色みを、別々に抑える
    return gloss, np.exp(.92 * d)
