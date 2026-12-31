# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""髪の面から毛を生やし、毛すじ → 房 → 交わり → 浮き毛の順に整える。
普通の Python で動かす（numpy と scipy）。長さの単位は全部 m

P, thin = comb(S, N, 40000); np.savez('strands.npz', P=P, thin=thin)"""
import numpy as np
from scipy.spatial import cKDTree

rng = np.random.default_rng(1)
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def grow(S, N, count, thick=0.004):
    """S：髪の面の点（上から下へM段, 横C列, 3）、N：外向き。毛を count 本返す"""
    M, C = S.shape[:2]
    x = rng.uniform(0, C - 1.001, count); j = x.astype(int); f = (x - j)[None, :, None]
    P = S[:, j] * (1 - f) + S[:, j + 1] * f
    n = unit(N[:, j] * (1 - f) + N[:, j + 1] * f)
    deep = rng.random(count) ** 1.3                      # 0 がいちばん外の毛
    t = np.linspace(0, 1, M)[:, None, None]
    P = P - n * deep[None, :, None] * thick * ease((t - 0.05) / 0.5)
    return P.transpose(1, 0, 2), n.transpose(1, 0, 2), deep

def path(P):
    """毛の通り道の近さを比べるための、5か所の点"""
    M = P.shape[1] - 1
    return np.concatenate([P[:, int(q * M)] * w for q, w in
                           ((.12, .7), (.3, 1), (.5, 1), (.7, 1), (.9, .9))], 1)

def pull(P, lead, much, start, reach):
    """毛を、芯の毛 lead のほうへ、横の向きにだけ寄せる。根もとは動かさない"""
    t = np.linspace(0, 1, P.shape[1]); C = P[lead]
    T = unit(np.gradient(C, axis=1)); d = P - C; d -= (d * T).sum(-1, keepdims=True) * T
    far = np.linalg.norm(d, axis=-1, keepdims=True)
    return P - d * much[:, None, None] * ease(t / start)[None, :, None] / (1 + (far / reach) ** 3)

def cling(P, per=9):
    """約9本を1すじに。7本に1本は、はぐれ毛として残す"""
    n = len(P); F = path(P); c = rng.choice(n, max(n // per, 1), replace=False)
    lead = c[cKDTree(F[c]).query(F)[1]]
    much = rng.uniform(.55, .86, n)[lead] * np.where(rng.random(n) < 1 / 7, .12, 1)
    return pull(P, lead, much, .14, .0026), lead

def tuft(P, N, deep, size=0.0023):
    """2〜3mmの房に寄せ、4割の房を奥へ沈めて溝を作る。内側3割の毛は裏打ちに残す"""
    K = P[:, int(P.shape[1] * .5)]; tree = cKDTree(K); done = np.zeros(len(P), bool); c = []
    for i in rng.permutation(len(P)):                    # 芯どうしを size 以上はなす
        if not done[i]: c.append(i); done[tree.query_ball_point(K[i], size)] = True
    c = np.array(c); g = cKDTree(K[c]).query(K)[1]; n = len(c)
    back = ease((.70 - deep) / .22)                      # 奥の毛ほど動かさない
    Q = pull(P, c[g], rng.uniform(.30, .60, n)[g] * back, .35, .006)
    sink = np.where(rng.random(n) < .40, -rng.uniform(1.2, 3.0, n), rng.uniform(-.2, .8, n)) * 1e-3
    t = np.linspace(0, 1, P.shape[1])
    return Q + N * (sink[g] * back)[:, None, None] * ease((t - .15) / .3)[None, :, None], g

def cross(P, N, lead, deep, share=.34):
    """浅い毛すじの約3割を、弓なりに1回だけ横へずらし、少し浮かせて交わらせる"""
    k = np.unique(lead, return_inverse=True)[1]; q = k.max() + 1
    shallow = np.bincount(k, deep, q) / np.bincount(k, minlength=q) < .5
    on = (rng.random(q) < share) & shallow
    side = (rng.normal(0, 2.6e-3, q) * on)[k]; up = (rng.uniform(.12, .5, q) * 1e-3 * on)[k]
    t = np.linspace(0, 1, P.shape[1]); bow = (np.sin(np.pi * np.clip((t - .1) / .5, 0, 1)) ** 1.5)[None, :, None]
    B = unit(np.cross(unit(np.gradient(P, axis=1)), N))
    return P + (B * side[:, None, None] + N * up[:, None, None]) * bow

def trim(P, g, size=(.007, .032), tail=.010):
    """毛先をそろえない。房の3割を7〜32mm短くし、同じ房の中でも1本ずつ長さを散らす"""
    n = g.max() + 1; L = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1); M = P.shape[1]
    cut = np.where(rng.random(n) < .30, rng.uniform(*size, n), rng.uniform(0, .004, n))[g]
    end = 1 - np.clip((cut + np.minimum(rng.exponential(tail, len(P)), 4 * tail)) / L, 0, .6)
    x = np.linspace(0, 1, M)[None] * end[:, None] * (M - 1); i = np.minimum(x.astype(int), M - 2)
    f = (x - i)[..., None]; r = np.arange(len(P))[:, None]
    return P[r, i] * (1 - f) + P[r, i + 1] * f

def stray(P, N, deep, count=800):
    """輪郭の浮き毛。外側の毛から枝分かれし、外へふくらむ短い毛を足す"""
    M = P.shape[1]; out = np.flatnonzero(deep < .05); w = rng.choice(out, count)
    L = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)[w]
    long = np.minimum((.030 * np.exp(rng.normal(0, .38, count))).clip(.012, .085), L * .5)
    a = rng.uniform(0, 1 - long / L); x = (a[:, None] + np.linspace(0, 1, M)[None] * (long / L)[:, None]) * (M - 1)
    i = np.minimum(x.astype(int), M - 2); f = (x - i)[..., None]; r = w[:, None]
    Q = P[r, i] * (1 - f) + P[r, i + 1] * f; n = unit(N[r, i]); t = np.linspace(0, 1, M)[None]
    kind = rng.choice(3, count, p=(.42, .40, .18))[:, None]   # 先が寝る／浮いたまま／先ほど立つ
    s = np.where(kind == 0, np.sin(np.pi * t) ** .85, np.where(kind == 1, ease(t / .7), t ** 1.6))
    high = (.0019 * np.exp(rng.normal(0, .5, count))).clip(.0006, .0078)
    side = unit(np.cross(unit(np.gradient(Q, axis=1)), n)) * (np.tan(np.radians(rng.normal(0, 10, count))) * long)[:, None, None] * t[..., None]
    return Q + n * (high[:, None] * s)[..., None] + side

def comb(S, N, count):
    """髪の面1枚から、毛の表を作る。返すのは 毛（本数, M, 3）と、浮き毛の印"""
    P, n, deep = grow(S, N, count)
    P, lead = cling(P)
    P, g = tuft(P, n, deep)
    P = trim(cross(P, n, lead, deep), g)
    F = stray(P, n, deep, max(count // 240, 1))          # 19万本に対して約800本の割合
    return np.concatenate([P, F]).astype('f4'), np.r_[np.zeros(len(P), bool), np.ones(len(F), bool)]
