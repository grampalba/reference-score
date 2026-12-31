# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""肌の材質。粗さの違う2層のつやと、皮膚の中で散る光"""
import bpy

def skin(base=(0.60, 0.385, 0.295, 1), rough=0.46, wide=0.65):
    m = bpy.data.materials.new('肌'); m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); link = t.links.new
    pos = t.nodes.new('ShaderNodeTexCoord').outputs['Object']

    # 毛穴。1mあたり1100個 ＝ 約0.9mmおき
    cell = t.nodes.new('ShaderNodeTexVoronoi')
    cell.inputs['Scale'].default_value = 1100
    link(pos, cell.inputs['Vector'])
    pore = t.nodes.new('ShaderNodeMapRange')      # 中心ほど低い、浅いくぼみ
    pore.interpolation_type = 'SMOOTHSTEP'
    pore.inputs['From Max'].default_value = 0.2
    pore.inputs['To Min'].default_value = -20e-6  # 深さ（m）
    pore.inputs['To Max'].default_value = 0
    link(cell.outputs['Distance'], pore.inputs['Value'])

    def layer(rough_mul, bump_mul):
        bump = t.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 1
        bump.inputs['Distance'].default_value = bump_mul
        link(pore.outputs['Result'], bump.inputs['Height'])
        b = t.nodes.new('ShaderNodeBsdfPrincipled')
        b.subsurface_method = 'RANDOM_WALK_SKIN'
        for name, v in {
            'Base Color': base, 'Roughness': rough * rough_mul,
            'Specular IOR Level': 0.50,
            'Subsurface Weight': 1.0,
            'Subsurface Radius': (1.0, 0.56, 0.355),
            'Subsurface Scale': 0.0019,
            'Subsurface Anisotropy': 0.0,
        }.items():
            b.inputs[name].default_value = v
        link(bump.outputs['Normal'], b.inputs['Normal'])
        return b.outputs[0]

    mix = t.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = wide            # 広い層の割合
    link(layer(0.95, 1.4), mix.inputs[1])         # 鋭い層。凹凸は強く
    link(layer(1.35, 0.3), mix.inputs[2])         # 広い層。凹凸は弱く
    link(mix.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return m
