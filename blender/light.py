# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""顔をねらう、四角い面の光"""
import math

import bpy
from mathutils import Vector

# 名前, 向き（度。画面の右が＋）, 高さ（度）, 横, 縦, 距離（m）, 明るさ
PANELS = (('主', 28, 24, 2.4, 2.0, 2.8, 5.0), ('反対側', -50, -5, 1.8, 2.8, 3.6, 1.0), ('下の照り返し', 0, -30, 1.4, 0.8, 1.5, 0.9),
          ('後ろ右', 143, 6, 0.7, 3.0, 4.4, 1.6), ('後ろ左', -143, 6, 0.7, 3.0, 4.4, 1.6))


def panel(face, name, az, el, w, h, far, k):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape, d.size, d.size_y = 'RECTANGLE', w, h
    d.energy = k * w * h * math.pi
    a, e = math.radians(az), math.radians(el)
    v = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(face) + v * far
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    o.visible_camera = False
    return o


def lights(face=(0, 0, 1.36), around=.45, back=.62):
    """face：顔の高さ（m）。正面は -Y。around：まわりの薄い白 back：カメラからだけ見える、背景の灰色"""
    w = bpy.data.worlds.new('まわり'); bpy.context.scene.world = w; w.use_nodes = True
    t = w.node_tree; t.nodes.clear(); new = t.nodes.new
    a, b = new('ShaderNodeBackground'), new('ShaderNodeBackground')
    a.inputs[0].default_value, b.inputs[0].default_value = (around,) * 3 + (1,), (back,) * 3 + (1,)
    mix = new('ShaderNodeMixShader'); t.links.new(new('ShaderNodeLightPath').outputs['Is Camera Ray'], mix.inputs[0])
    t.links.new(a.outputs[0], mix.inputs[1]); t.links.new(b.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], new('ShaderNodeOutputWorld').inputs[0])
    return [panel(face, *p) for p in PANELS]
