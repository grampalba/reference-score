# このリポジトリで作業するAIへ

- 見本に合わせて3Dや絵を直す作業なら、先に `GUIDE.md` を読む。道具の使い方は `README.md`。
- 点の計算は、Python（`mihon/measure.py`・`mihon/whole.py`）と、ブラウザ（`view/core.js`・`view/whole.js`）の両方にある。片方を変えたら、もう片方も同じに直す。`tests/` が一致を確かめる。
- 点を上げる目的で、計算、合格の点、範囲を変えない。
- `blender/` の値を変える時は、描いた絵を見比べてから決める。
- 変えたら `python -m unittest discover -s tests` を通す。
- 利用者の見本の絵、結果（`result/`）、描いた物（`out/`）は、コミットに入れない。
- 参考にしたコードを足す時は、ライセンスを確かめ、`SOURCES.md` と `licenses/` に書く。
