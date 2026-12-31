# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""見本の絵と、Blender のカメラをぴったり重ねる"""
import bpy


def camera(W, H, F, cx=None, cy=None, name='見本のカメラ'):
    """W, H：見本の横と縦（画素） F：焦点距離（画素） cx, cy：光軸が見本のどこを通るか（左上が 0。省くと、真ん中）"""
    cx, cy = W / 2 if cx is None else cx, H / 2 if cy is None else cy
    data = bpy.data.cameras.new(name); cam = bpy.data.objects.new(name, data)
    sc = bpy.context.scene; sc.collection.objects.link(cam); sc.camera = cam
    data.sensor_fit = 'HORIZONTAL'; data.sensor_width = 36
    data.lens = F / W * 36
    data.shift_x = (W / 2 - cx) / W
    data.shift_y = (cy - H / 2) / W      # 縦も、横幅 W で割る。縦で割ると、絵が上下にずれる
    return cam


def across(cam):
    """写る広さを変えずに、横幅で決めるカメラへそろえる。Blender の初期設定（AUTO）は、縦長の絵では、縦で決めている"""
    data, r = cam.data, bpy.context.scene.render; tall = r.resolution_y * r.pixel_aspect_y / (r.resolution_x * r.pixel_aspect_x); fit = data.sensor_fit
    if fit == 'VERTICAL' or fit == 'AUTO' and tall > 1:
        data.lens *= tall * (data.sensor_width / data.sensor_height if fit == 'VERTICAL' else 1); data.ortho_scale /= tall; data.shift_x *= tall; data.shift_y *= tall
    data.sensor_fit = 'HORIZONTAL'


def settle(cam, W, scale, x, y):
    """描いた絵の、絵全体のずれを、カメラで直す。W：見本の横幅（画素。ずれは、見本の画素で数えている） scale, x, y：score.py が出すずれ（大きさ何倍、右へ何画素、下へ何画素）

    正面から描く、平行な絵か望遠の絵で使う。向きや距離の違いは、これでは直らない"""
    across(cam); data = cam.data
    data.shift_x = (data.shift_x + x / W) / scale; data.shift_y = (data.shift_y - y / W) / scale
    data.lens /= scale; data.ortho_scale *= scale
