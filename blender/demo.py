# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""のっぺらぼうのマネキンに髪をのせて、1枚描く。このフォルダの部品（カメラ、光、肌、髪、仕上げ）を全部通す見本
blender -b --factory-startup --python blender/demo.py -- out/hair.npz out/demo.png [--dark 髪の濃さ] [--size 600] [--samples 64] [--gpu]"""
import argparse
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import camera  # noqa: E402
from hair import GOLD, hair  # noqa: E402
from light import lights  # noqa: E402
from render import setup, shoot  # noqa: E402
from skin import skin  # noqa: E402
import strands_in  # noqa: E402

p = argparse.ArgumentParser(); p.add_argument('hair'); p.add_argument('out'); p.add_argument('--dark', type=float, default=1); p.add_argument('--size', type=int, default=600); p.add_argument('--samples', type=int, default=64); p.add_argument('--gpu', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True); W, H = a.size, a.size * 5 // 4


def lathe(name, line, n=96):
    """線（半径 x, 奥行きの半径 y, 高さ z）を、ぐるりと回した形"""
    v = [(x * math.sin(q), y * math.cos(q), z) for x, y, z in line for q in (2 * math.pi * i / n for i in range(n))]
    f = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(line) - 1) for i in range(n)]
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.shade_smooth(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o


ease = lambda t: t * t * (3 - 2 * t)
head = [(.074 * s, .092 * s, 1.36 + .112 * math.cos(q)) for q in (math.pi * i / 64 for i in range(1, 64)) for s in (math.sin(q) * (1 - .16 * max(-math.cos(q), 0)),)]
neck = [(.040 + .012 * (1 - s), .044 + .012 * (1 - s), 1.30 - .085 * s) for s in (i / 20 for i in range(21))]
stand = [(.043 + .125 * ease(s) ** .8, .047 + .050 * ease(s) ** .8, 1.225 - .075 * s ** 1.5) for s in (i / 40 for i in range(41))] + [(.172, .100, 1.12), (.165, .095, 1.0)]
cloth = bpy.data.materials.new('台の布'); cloth.use_nodes = True; b = cloth.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.045, .05, .06, 1); b.inputs['Roughness'].default_value = .9; b.inputs['Sheen Weight'].default_value = .4
body = skin()
for n, l, m in (('頭', head[::-1], body), ('首', neck[::-1], body), ('台', stand[::-1], cloth)): lathe(n, l).data.materials.append(m)
strands_in.load(a.hair, hair(GOLD, a.dark), radius=.00006)
cam = camera(W, H, F=W * 4.1); cam.location = (0, -1.55, 1.33); cam.rotation_euler = (math.pi / 2, 0, 0)
lights((0, 0, 1.36)); sc = setup(W, H, a.samples)
if a.gpu:
    c = bpy.context.preferences.addons['cycles'].preferences; c.refresh_devices(); sc.cycles.device = 'GPU'
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: c.compute_device_type = kind; break
        except TypeError: pass
    for d in c.devices: d.use = True
print('描いた:', shoot(a.out))
