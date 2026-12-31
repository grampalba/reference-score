# SPDX-License-Identifier: (MIT OR GPL-3.0-or-later) AND Apache-2.0
"""仕上げの式。明るい所だけを丸める。x は線形の色（縦, 横, 3）。もとは Khronos PBR Neutral。Python に書き直し、暗い所の色を引く段を省いた（SOURCES.md）

shoulder のもと: https://github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/pbrNeutral.glsl
Copyright 2024 The Khronos Group, Inc.
shoulder だけは、Apache-2.0（全文は licenses/apache-2.0.txt）"""
import numpy as np


def shoulder(x, a=0.76, d=0.15):
    p = x.max(-1, keepdims=True)
    hot = p > a                       # a より暗い所は、そのまま
    n = np.where(hot, 1 - (1 - a)**2 / np.maximum(p - a + 1 - a, 1e-6), p)
    g = 1 - 1 / (d * (p - n) + 1)
    return np.where(hot, x * n / np.maximum(p, 1e-6) * (1 - g) + n * g, x)


def finish(x, seed=0):
    """丸めて sRGB へ変え、1段より細かい乱数を足す（なめらかな背景の、しま模様を防ぐ）。返すのは、8ビットの段にそろえた 0〜1"""
    x = np.clip(shoulder(np.maximum(x, 0)), 0, 1)
    x = np.where(x > .0031308, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055, 12.92 * x)
    return np.clip(np.floor(x * 255 + np.random.default_rng(seed).random(x.shape)), 0, 255) / 255
