# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""描画の設定と、描いて仕上げるまで"""
import os
import tempfile

import bpy
import numpy as np

from tone import finish


def setup(width=1200, height=1500, samples=192):
    """2倍の大きさで描いて、半分に縮める（毛が1画素より細いため）。動画は samples=96"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 12, 5, 6
    c.transmission_bounces, c.transparent_max_bounces = 10, 64
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8
    c.sample_clamp_direct = 12
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width * 2, height * 2, 100
    return sc


def shoot(out):
    """線形の色のまま描いて、縮めて、仕上げの式をかけて、PNG にする"""
    sc = bpy.context.scene; out = os.path.abspath(out); base, ext = os.path.splitext(out); os.makedirs(os.path.dirname(out), exist_ok=True); room = tempfile.TemporaryDirectory(); raw = os.path.join(room.name, 'raw.exr')
    if os.path.exists(out): os.replace(out, f'{base}_前の版{ext}')      # 描画の失敗を「変化なし」と間違えないように、前の絵は名前を変えておく
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(raw); w, h = im.size; a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3]
    a = finish(a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)))
    p = bpy.data.images.new('仕上げ', w // 2, h // 2); p.colorspace_settings.name = 'sRGB'
    p.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2])]).astype('f4').ravel()); p.filepath_raw = out; p.file_format = 'PNG'; p.save(); room.cleanup()
    return out
