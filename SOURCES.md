# もとにした物と、ライセンス

2026年12月31日に、それぞれの配布元で確かめました。

## このリポジトリのコードに関わる物

| 名前 | ライセンス | 使った所 |
| --- | --- | --- |
| [Khronos ToneMapping（PBR Neutral）](https://github.com/KhronosGroup/ToneMapping) | Apache-2.0（`licenses/apache-2.0.txt`） | `blender/tone.py` の `shoulder`。元の式をPythonに書き直し、暗い所の色を引く段を省いた |
| [mesh-2-hair](https://github.com/vibegameengine/mesh-2-hair) | MIT（`licenses/mesh-2-hair.txt`） | `blender/strands.py` の、毛先へ向けて房を寄せる考え方 |
| [Nobody](https://github.com/EddizEge/nobody) | MIT（`licenses/nobody.txt`） | `blender/skin.py` の、つやを2層にする考え方と、一部の数値 |
| [AnyHair](https://github.com/baitouwuya/any-hair) | Apache-2.0（`licenses/apache-2.0.txt`。Copyright 2026 baitouwuya） | 元の制作で、毛の根もとの場所と重なりの計算に使った。このリポジトリにコードは入っていない |

`samples/` の絵は、`blender/demo.py` で描いたマネキンです。実在の人や、既存のキャラクターは使っていません。

## 動かす時に使う物（入っていません）

| 名前 | ライセンス | 使う所 |
| --- | --- | --- |
| [Blender 5.3.1](https://www.blender.org/) | GPL | `blender/` の描画 |
| [NumPy](https://numpy.org/) | BSD-3-Clause | 点の計算 |
| [Pillow](https://python-pillow.org/) | MIT-CMU | 絵の読み書き |
| [SciPy](https://scipy.org/) | BSD-3-Clause | `blender/strands.py` |
| [OpenCV](https://opencv.org/) | Apache-2.0 | `blender/split.py` |

`docs/recipe.md` に出てくる道具とモデルは、その章にURLを書きました。使う前に、それぞれのライセンスを見てください。
