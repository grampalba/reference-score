"""お試しの絵から、範囲のファイルと、画面に入れるデータ（view/sample.js）を作る
絵は blender/demo.py で描いた物: python3 samples/make.py 見本.png 直す前.png 直したあと.png"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
HAIR = [(190, 420), (182, 560), (430, 300), (418, 370), (300, 200)]; NOT = [(320, 340), (280, 540), (60, 300), (320, 640), (150, 640)]      # 色を取る点（髪、髪ではない所）


def color(a, p):
    x, y = p; return '#%02x%02x%02x' % tuple(int(round(v)) for v in a[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0))


for src, name in zip(sys.argv[1:], ('ref', 'before', 'after')): Image.open(src).convert('RGB').save(HERE / f'{name}.jpg', quality=93, subsampling=0)
a = np.asarray(Image.open(HERE / 'ref.jpg'), float); hair = dict(part=[color(a, p) for p in HAIR], other=[color(a, p) for p in NOT], blur=6)
box = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
spec = dict(ref='ref.jpg', **{'pass': 90}, areas=[dict(name='左の束', points=box(105, 340, 262, 665), **hair), dict(name='右の束', points=box(392, 340, 535, 665), **hair), dict(name='前髪', points=box(246, 175, 400, 262), **hair),
            dict(name='顔の肌（色だけ）', points=[[262, 285], [385, 285], [385, 400], [350, 450], [295, 450], [262, 400]], part=[], other=[], blur=2.5)])
(HERE / 'ref.json').write_text(json.dumps(spec, ensure_ascii=False, indent=1), 'utf-8')
uri = {n: 'data:image/jpeg;base64,' + base64.b64encode((HERE / f'{n}.jpg').read_bytes()).decode() for n in ('ref', 'before', 'after')}
(HERE.parent / 'view/sample.js').write_text('// お試しの絵（samples/make.py が作る）\nconst SAMPLE = ' + json.dumps(dict(uri, json=spec), ensure_ascii=False) + ';\n', 'utf-8')
