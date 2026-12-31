# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""髪の材質（Principled Hair BSDF の Huang モデル）"""
import math

import bpy

BLACK = (0.80, 1.12, 1.30)      # 光を吸う強さ（赤・緑・青）。黒髪
GOLD = (0.045, 0.145, 0.42)      # 金髪（デモ用）


def hair(absorb=BLACK, dark=1.0):
    m = bpy.data.materials.new('髪'); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    h = t.nodes.new('ShaderNodeBsdfHairPrincipled')
    h.model = 'HUANG'
    h.parametrization = 'ABSORPTION'
    for name, v in {
        'Absorption Coefficient': tuple(a * dark for a in absorb),
        'Roughness': 0.12, 'Random Roughness': 0.2,
        'IOR': 1.55, 'Offset': math.radians(2.5),
        'Aspect Ratio': 0.80,                     # 毛の断面のだ円
    }.items():
        h.inputs[name].default_value = v
    t.links.new(h.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return m
