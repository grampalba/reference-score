# もとにした物と、ライセンス

2026年12月31日に、それぞれの配布元で確かめました。

## このリポジトリのコードに関わる物

| 名前 | ライセンス | 使った所 |
| --- | --- | --- |
| [Khronos ToneMapping（PBR Neutral）](https://github.com/KhronosGroup/ToneMapping) | Apache-2.0（`licenses/apache-2.0.txt`）。Copyright 2024 The Khronos Group, Inc. | `blender/tone.py` の `shoulder`。もとは [`pbrNeutral.glsl`](https://github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/pbrNeutral.glsl)。元の式をPythonに書き直し、暗い所の色を引く段を省いた |
| [mesh-2-hair](https://github.com/vibegameengine/mesh-2-hair) | MIT（`licenses/mesh-2-hair.txt`） | `blender/strands.py` の、毛先へ向けて房を寄せる考え方 |
| [Nobody](https://github.com/EddizEge/nobody) | MIT（`licenses/nobody.txt`） | `blender/skin.py` の、つやを2層にする考え方と、一部の数値 |

`refscore/spots.py` は、2枚の絵の差をOpenCVで測って悪い所を示すやり方（[Jackさんの紹介](https://x.com/Jackmudr/status/2138045397004390723)）を参考に、NumPyだけで書きました。いちばん良い版を残して戻す、上限の回数を決めて止める、奥行きも見る、という進め方（`refscore/keep.py`、`refscore/depth.py`）も、同じ紹介を参考にしました。OpenCVのコードは入っておらず、点をつける道具を動かすのにOpenCVは要りません。

`blender/` のコードは、BlenderのPythonの機能を使います。Blender本体はGPLなので、`blender/` のコードは、MITか、GPL（バージョン3以降、`licenses/gpl-3.0.txt`）の、好きなほうで使えるようにしました（[Blender公式の説明](https://www.blender.org/support/faq/)）。もとにしたMITとApache-2.0の部分は、どちらもGPLのバージョン3と両立します（[GNUの一覧](https://www.gnu.org/licenses/license-list.html)）。

`samples/` の絵は、`blender/demo.py` で描いたマネキンです。実在の人や、既存のキャラクターは使っていません。

## 動かす時に使う物（入っていません）

| 名前 | ライセンス | 使う所 |
| --- | --- | --- |
| [Blender 5.3.1](https://www.blender.org/) | GPL | `blender/` の描画 |
| [NumPy](https://numpy.org/) | BSD-3-Clause | 点の計算 |
| [Pillow](https://python-pillow.org/) | MIT-CMU | 絵の読み書き |
| [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf) | Apache-2.0（同じ名前でも、BaseとLargeは商用に使えない別の条件） | `score.py --depth` の、奥行きの推定 |
| [PyTorch](https://pytorch.org/)・[Transformers](https://github.com/huggingface/transformers) | PyTorchはBSD-3-Clauseが中心で、配布物にはApache-2.0などの部品も入っている。TransformersはApache-2.0 | 同上 |
| [SciPy](https://scipy.org/) | BSD-3-Clause | `blender/strands.py` |
| [OpenCV](https://github.com/opencv/opencv) | Apache-2.0。Python用の `opencv-python` はMITで、中にLGPL-2.1のFFmpegなどが入っている | `blender/split.py`（つやと皮膚の色を分ける時だけ） |

`docs/recipe.md` の髪の章に出てくる [AnyHair](https://github.com/baitouwuya/any-hair)（Apache-2.0）は、元の制作で使った道具です。コードはこのリポジトリに入っていません。ほかに名前が出てくる次の物も、入っていません。使う前に、それぞれの配布元でライセンスを見てください。

- [GNM](https://github.com/google/GNM)（[モデル](https://huggingface.co/google/gnm-v4)）、[GLR](https://huggingface.co/google/glr-v4)：頭の形と、顔の目印
- [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html)：骨のデータ。配る時は、決められた名前の表示が要る
- [ThreadFit](https://github.com/ycwdjb599-hub/ThreadFit)：布の計算。付いてくる服や動きの見本は、コードと別の条件
- [Handcraft](https://github.com/kevintngo/handcraft)：手の動き
