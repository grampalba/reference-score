"""見本の絵と、Blender のカメラをぴったり重ねる"""
import bpy


def camera(W, H, F, cx=None, cy=None, name='見本のカメラ'):
    """W, H：見本の横と縦（画素） F：焦点距離（画素） cx, cy：光軸が見本のどこを通るか（左上が 0。省くと、まん中）"""
    cx, cy = W / 2 if cx is None else cx, H / 2 if cy is None else cy
    data = bpy.data.cameras.new(name); cam = bpy.data.objects.new(name, data)
    sc = bpy.context.scene; sc.collection.objects.link(cam); sc.camera = cam
    data.sensor_fit = 'HORIZONTAL'; data.sensor_width = 36
    data.lens = F / W * 36
    data.shift_x = (W / 2 - cx) / W
    data.shift_y = (cy - H / 2) / W      # 縦も、横幅 W で割る。縦で割ると、絵が上下にずれる
    return cam
