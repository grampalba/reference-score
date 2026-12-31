# もとにした物と、ライセンス

2026年12月31日に、それぞれの配布元で確かめました。

## このリポジトリのコードに関わる物

| 名前 | ライセンス | 使った所 |
| --- | --- | --- |
| [Khronos ToneMapping（PBR Neutral）](https://github.com/KhronosGroup/ToneMapping) | Apache-2.0（`licenses/apache-2.0.txt`） | `blender/tone.py` の `shoulder`。元の式をPythonに書き直し、暗い所の色を引く段を省いた |
| [mesh-2-hair](https://github.com/vibegameengine/mesh-2-hair) | MIT（`licenses/mesh-2-hair.txt`） | `blender/strands.py` の、毛先へ向けて房を寄せる考え方 |
| [Nobody](https://github.com/EddizEge/nobody) | MIT（`licenses/nobody.txt`） | `blender/skin.py` の、つやを2層にする考え方と、一部の数値 |

`refscore/spots.py` は、2枚の絵の差をOpenCVで測って悪い所を示すやり方（[Jackさんの紹介](https://x.com/Jackmudr/status/2138045397004390723)）を参考に、NumPyだけで書きました。OpenCVのコードは入っておらず、点をつける道具を動かすのにOpenCVは要りません。

`blender/` のコードは、BlenderのPythonの機能を使います。Blender本体はGPLですが、MITはGPLと両立するライセンスです（[GNUの一覧](https://www.gnu.org/licenses/license-list.html#Expat)）。

`samples/` の絵は、`blender/demo.py` で描いたマネキンです。実在の人や、既存のキャラクターは使っていません。

## 動かす時に使う物（入っていません）

| 名前 | ライセンス | 使う所 |
| --- | --- | --- |
| [Blender 5.3.1](https://www.blender.org/) | GPL | `blender/` の描画 |
| [NumPy](https://numpy.org/) | BSD-3-Clause | 点の計算 |
| [Pillow](https://python-pillow.org/) | MIT-CMU | 絵の読み書き |
| [SciPy](https://scipy.org/) | BSD-3-Clause | `blender/strands.py` |
| [OpenCV](https://github.com/opencv/opencv) | Apache-2.0。Python用の `opencv-python` はMITで、中にLGPL-2.1のFFmpegなどが入っている | `blender/split.py`（つやと皮膚の色を分ける時だけ） |

`docs/recipe.md` の髪の章に出てくる [AnyHair](https://github.com/baitouwuya/any-hair)（Apache-2.0）は、元の制作で使った道具です。コードはこのリポジトリに入っていません。ほかの道具とモデルは、その章にURLを書きました。使う前に、それぞれのライセンスを見てください。
