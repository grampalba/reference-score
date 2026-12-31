# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""角膜の材質。虹彩は、この奥に別の面として置く"""
import bpy

def cornea(ior=1.376):
    m = bpy.data.materials.new('角膜'); m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); link = t.links.new
    new = t.nodes.new

    refr = new('ShaderNodeBsdfRefraction')
    refr.inputs['IOR'].default_value = ior
    refr.inputs['Roughness'].default_value = 0
    gloss = new('ShaderNodeBsdfAnisotropic')      # つや（Glossy BSDF）
    gloss.inputs['Roughness'].default_value = 0.07
    fres = new('ShaderNodeFresnel')
    fres.inputs['IOR'].default_value = ior
    lens = new('ShaderNodeMixShader')
    link(fres.outputs[0], lens.inputs[0])
    link(refr.outputs[0], lens.inputs[1])
    link(gloss.outputs[0], lens.inputs[2])

    # 影の光と拡散の光には、透明な面として扱う
    path = new('ShaderNodeLightPath')
    either = new('ShaderNodeMath'); either.operation = 'MAXIMUM'
    link(path.outputs['Is Shadow Ray'], either.inputs[0])
    link(path.outputs['Is Diffuse Ray'], either.inputs[1])
    out = new('ShaderNodeMixShader')
    link(either.outputs[0], out.inputs[0])
    link(lens.outputs[0], out.inputs[1])
    link(new('ShaderNodeBsdfTransparent').outputs[0], out.inputs[2])
    link(out.outputs[0], new('ShaderNodeOutputMaterial').inputs[0])
    return m
