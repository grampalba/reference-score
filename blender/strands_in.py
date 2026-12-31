# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""毛の表（strands.npz）を、Blender の毛にする"""
import bpy
import numpy as np


def load(path, material, radius=.000045):
    """radius：毛の半径（m）"""
    z = np.load(path); P, thin = z['P'], z['thin']; n, M = P.shape[:2]
    rng = np.random.default_rng(2)
    h = bpy.data.hair_curves.new('髪'); h.add_curves([M] * n)
    h.attributes['position'].data.foreach_set('vector', P.ravel())

    L = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)[:, None]
    t = np.linspace(0, 1, M)[None]
    blunt = (rng.random((n, 1)) < .92) & ~thin[:, None]        # 9割は、はさみで切った太い先
    end = np.where(blunt, .0014, .025)                         # 先が細くなり始める長さ（m）
    r = radius * rng.uniform(.8, 1.2, (n, 1)) * np.where(thin[:, None], .62, 1)
    r = r * (.6 + .4 * np.clip(t / .05, 0, 1)) * np.clip((1 - t) * L / end, np.where(blunt, .62, .14), 1) ** .7
    h.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', r.astype('f4').ravel())

    ob = bpy.data.objects.new('髪', h); bpy.context.scene.collection.objects.link(ob)
    h.materials.append(material)
    bpy.context.scene.cycles_curves.shape = 'RIBBONS'
    return ob
