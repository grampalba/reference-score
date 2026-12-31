# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""マネキンの髪の面を作り、毛の表にする（普通の Python で動かす）
python3 blender/demo_strands.py out/hair.npz [--fall 毛先のふくらみ m] [--long 肩からの長さ m] [--count 本数]"""
import argparse
import os

import numpy as np

import strands

HEAD, SIZE = np.array([0, 0, 1.36]), np.array([.074, .092, .112])      # 頭の真ん中と、半径（m）


def surface(a0, a1, fall, long, short=None, lift=.007, rows=48, cols=40):
    """つむじから、頭にそって下り、耳の高さからまっすぐ落ちる髪の面。a0〜a1：向き（度。0 が正面 = -Y、＋が画面の右）
    short：前髪。頭にそったまま、この角度で終わる"""
    a = np.radians(np.linspace(a0, a1, cols))[None]; t = np.linspace(0, 1, rows)[:, None]
    q = np.radians(6 + (short - 6) * t) if short else np.radians(6 + 84 * np.clip(t / .5, 0, 1))
    out = np.stack([np.sin(a) * np.sin(q), -np.cos(a) * np.sin(q), np.cos(q) + 0 * a], -1); P = HEAD + out * (SIZE + lift)
    N = out / (SIZE + lift); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    if not short:
        s = np.clip((t - .5) / .5, 0, 1); flat = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); P = P + flat * (fall * np.sin(np.pi * np.minimum(s * .8, 1)))[..., None]; P[..., 2] -= (long * s)
    return P, N


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--fall', type=float, default=.010); p.add_argument('--long', type=float, default=.17); p.add_argument('--count', type=int, default=60000); a = p.parse_args()
    parts = [strands.comb(*surface(a0, a1, a.fall, a.long, s), int(a.count * k)) for a0, a1, s, k in ((38, 180, None, .42), (-180, -38, None, .42), (-44, 44, 62, .16))]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); np.savez(a.out, P=np.concatenate([p for p, _ in parts]), thin=np.concatenate([t for _, t in parts])); print(a.out, sum(len(p) for p, _ in parts), '本')
