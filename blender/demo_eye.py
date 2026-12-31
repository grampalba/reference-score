# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""目を1つ描く。角膜（eye.py）の奥の虹彩が、黒くつぶれずに見えるかを確かめる
blender -b --factory-startup --python blender/demo_eye.py -- out/eye.png [--turn 25] [--size 400]"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import camera  # noqa: E402
from eye import cornea  # noqa: E402
from light import lights  # noqa: E402
from render import setup, shoot  # noqa: E402

p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--turn', type=float, default=20); p.add_argument('--size', type=int, default=400); p.add_argument('--samples', type=int, default=64); a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
N, BALL, RIM, RISE = 256, .012, .0060, .0026; FRONT = math.sqrt(BALL ** 2 - RIM ** 2); MID = 1.36      # 分割、眼球の半径、黒目のふちの半径、角膜のふくらみ、黒目の面までの奥行き、目の高さ（m）


def turned(name, line, material, paint=None):
    """線（半径, 前への長さ）を、前後の軸で回した形。前は -Y"""
    q = np.arange(N) * 2 * np.pi / N; r, d = np.array(line).T; v = np.stack([r[:, None] * np.cos(q), np.repeat(-d[:, None], N, 1), r[:, None] * np.sin(q)], -1).reshape(-1, 3); k = len(line)
    f = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(k - 1) for j in range(N)]
    m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], f); m.shade_smooth(); m.materials.append(material)
    if paint is not None: m.color_attributes.new('色', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', paint.astype('f4').ravel())
    o = bpy.data.objects.new(name, m); o.location = (0, 0, MID); o.rotation_euler = (0, 0, math.radians(a.turn)); bpy.context.scene.collection.objects.link(o); return o


def plain(name, color, rough, attr=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0 if attr else .5      # 虹彩のつやは、手前の角膜が受け持つ
    if attr: n = m.node_tree.nodes.new('ShaderNodeVertexColor'); n.layer_name = attr; m.node_tree.links.new(n.outputs[0], b.inputs['Base Color'])
    return m


back = [(BALL * math.sin(t), BALL * math.cos(t)) for t in np.linspace(math.asin(RIM / BALL), math.pi - .01, 80)]
turned('白目', back, plain('白目', (.78, .74, .71), .25))
s = np.linspace(0, 1, 90); rng = np.random.default_rng(3)      # 虹彩: 中心からのすじを、場所ごとの乱数で作る
streak = lambda n: np.interp(np.arange(N) * n / N, np.arange(n + 1), np.append(rng.random(n), 0)); fiber = .55 * streak(90) + .45 * streak(40)
tone = (.35 + .9 * fiber[None] ** 1.6) * (.75 + .5 * np.exp(-((s - .48) / .13) ** 2))[:, None]; dark = np.clip((s - .36) / .035, 0, 1) * (1 - .85 * np.clip((s - .84) / .16, 0, 1) ** 1.5)
rgb = np.array([.20, .115, .062])[None, None] * (tone * dark[:, None])[..., None]; turned('虹彩', [(RIM * v, FRONT - .0009 * (1 - v)) for v in s], plain('虹彩', (0, 0, 0), .6, '色'), np.dstack([rgb, np.ones(rgb.shape[:2])]))
R = (RIM ** 2 + RISE ** 2) / (2 * RISE); turned('角膜', [(R * math.sin(t), FRONT + RISE - R + R * math.cos(t)) for t in np.linspace(math.asin(RIM / R), .002, 60)], cornea())
cam = camera(a.size, a.size, F=a.size * 9.5); cam.location = (0, -.28, MID); cam.rotation_euler = (math.pi / 2, 0, 0)
lights((0, 0, MID)); setup(a.size, a.size, a.samples); print('描いた:', shoot(a.out))
