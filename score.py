#!/usr/bin/env python3
"""見本を100点として、いまの絵に、場所ごとの点をつける。

  python3 score.py 見本.png いまの絵.png                                  絵全体を、自動で場所に分けて量る
  python3 score.py 見本.png 正面.png  見本の横.png 横.png  --note 耳を前へ開いた
  python3 score.py 範囲.json いまの絵.png                                 自分で囲んだ場所だけを量る
  python3 score.py 見本.png いまの絵.png --align                          絵全体の位置と大きさのずれを直してから量る
  python3 score.py 見本.png いまの絵.png --file キャラ.blend               いちばん良い版の絵とファイルを、result/best/ に残す
  python3 score.py --back                                                 ファイルを、いちばん良い版へ戻す
  python3 score.py 見本.png いまの絵.png --depth                          AIに奥行きを推定させて、出すぎ・引っこみすぎもさがす

範囲のファイル（.json）は、view/pick.html で作る。見本の絵は、範囲のファイルと同じフォルダに置く。
結果は result/ に出る。index.html = 見る物、scores.json = 点、over/ = 重ねた図、history.json = これまでの点、best/ = いちばん良い版"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from refscore import align as A
from refscore import depth as D
from refscore import keep as K
from refscore import measure as M
from refscore import report as R
from refscore import spots as S
from refscore import whole as W


def picture(path): im = Image.open(path).convert('RGBA'); return Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im).convert('RGB')      # 透明な所は白にする


def load(path, size=None):
    """絵を sRGB の 0〜1 で読む。size があれば、見本の大きさにそろえる"""
    im = picture(path)
    if size and im.size != size:
        if abs(im.width / im.height / (size[0] / size[1]) - 1) > .01: raise SystemExit(f'縦横の比が、見本と違う: 見本 {size[0]}×{size[1]}、{path} {im.width}×{im.height}')
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im, float) / 255


def rounded(r): return {k: round(v, 5 if k == 'area' else 1) if isinstance(v, float) else v for k, v in r.items() if k not in ('id', 'spot')}


def lay(src, shot, align, seen):
    """見本と、いまの絵を読む。絵全体のずれを量って seen に残し、align なら、いまの絵のほうを直す"""
    a = picture(src); b = picture(shot); now = None if align else load(shot, a.size); key = (str(src), str(shot))
    if key not in seen: seen[key] = A.find(a, b)
    if align: d = seen[key]; now = np.asarray(A.frame(b, a.size, d['scale'], d['x'], d['y']), float) / 255
    return np.asarray(a, float) / 255, now


def run(pairs, align=False, seen=None, depth=False):
    """[(見本の絵か範囲のファイル, いまの絵), ...] を量る。返すのは、点の一覧、重ねた図、向きごとの点の地図、向きごとの差の大きい所。seen には、絵全体のずれが入る"""
    rows, pics, maps, gaps = [], [], {}, {}; seen = {} if seen is None else seen; tail = '-位置合わせ' if align else ''      # 位置を合わせた点は、合わせていない点とはくらべない
    for spec, shot in pairs:
        spec = Path(spec)
        if spec.suffix.lower() != '.json':
            ref, now = lay(spec, shot, align, seen); got, A, B, f = W.measure(ref, now); ruler = hashlib.sha256(spec.read_bytes()).hexdigest()[:12] + '-全体2' + tail; maps[spec.stem] = R.chart(ref, now, A, B, f, got); q, e, L = S.find(ref, now, A, got); gaps[spec.stem] = dict(list=[{k: v for k, v in s.items() if k != 'id'} for s in q], pic=R.heat(ref, now, e, q, f))
            if depth: q, e, far = D.compare(*D.guess(ref, now), A, B, f, got); gaps[spec.stem]['depth'] = dict(list=q, mean=round(far, 1), pic=R.relief(ref, now, e, q))
            for r in got: rows.append(dict(view=spec.stem, whole=True, **rounded(r), advice=M.advice(r), ruler=ruler, goal=90)); pics.append(R.triple(ref, now, R.place(A, B, f, r['id'], ref.shape), most=1100))
            continue
        d = json.loads(spec.read_text('utf-8')); src = spec.parent / d['ref']
        if not src.exists(): raise SystemExit(f'見本の絵が無い: {src}（範囲のファイルと同じフォルダに置く）')
        ref, now = lay(src, shot, align, seen); sha = hashlib.sha256(src.read_bytes()).hexdigest()
        for a in d['areas']:
            r, mark = M.measure(ref, now, a)
            ruler = hashlib.sha256(json.dumps([sha, a['points'], a.get('part'), a.get('other'), a.get('blur', 6)]).encode()).hexdigest()[:12] + tail      # 物さしの印。範囲や色を変えたら、前の点とはくらべない
            rows.append(dict(view=spec.stem + '（囲んだ場所）', whole=False, name=a['name'], **rounded(r), advice=M.advice(r), ruler=ruler, goal=d.get('pass', 90)))
            pics.append(R.triple(ref, now, mark))
    return rows, pics, maps, gaps


def talk(v, best, a):
    """判定と、次にする事を、言葉にする"""
    name = f"（{best['time'][5:16]}{' ' + best['note'] if best['note'] else ''}）" if best else ''
    head = {'最初': 'この版を、いちばん良い版として残した', '採用': '良くなった。この版を、いちばん良い版として残した', '横ばい': 'はっきりした変化はない。いちばん良い版は、そのまま', '不合格': f'悪くなった。いちばん良い版{name}へ戻してから、別の直し方にする' + ('（python3 score.py --back' + (f' --out {a.out}' if a.out != 'result' else '') + '）' if best and best['files'] else ''), '保留': '判定していない'}[v['state']]
    return [f"判定: {v['state']}。{head}"] + [f'  理由: {w}' for w in v['why']] + [f'  下がった場所: {w}' for w in v['down'][:3]] + ([f"止める: {v['stop']}。いちばん良い版{name}を見せて、進め方を人に確かめる"] if v['stop'] else [])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('pairs', nargs='*', metavar='見本 いまの絵'); p.add_argument('--out', default='result', help='結果を置くフォルダ'); p.add_argument('--note', default='', help='何を直したか。これまでの点といっしょに残る')
    p.add_argument('--align', action='store_true', help='絵全体の位置と大きさのずれを直してから量る。カメラを直せない時だけ使う')
    p.add_argument('--file', action='append', default=[], metavar='ファイル', help='いまの絵を作ったファイルかフォルダ。良い版の絵といっしょに残し、--back で戻す。何度でも書ける'); p.add_argument('--back', action='store_true', help='--file のファイルを、いちばん良い版へ戻す')
    p.add_argument('--goal', type=int, default=90, help='全体の点の目標（はじめは90）'); p.add_argument('--limit', type=int, default=30, help='直す回数の上限（はじめは30）'); p.add_argument('--patience', type=int, default=5, help='いちばん良い版を、何回続けて超えなかったら止めるか（はじめは5）')
    p.add_argument('--depth', action='store_true', help='奥行きの検査もする（requirements-depth.txt の部品が要る）')
    p.add_argument('--strict', action='store_true', help='合格に届かない場所があれば、終わりの番号を 1 にする'); a = p.parse_args()
    if a.back:
        best, done, kept = K.back(a.out); print(f"いちばん良い版（{best['time']}{' ' + best['note'] if best['note'] else ''}）へ戻した:"); print('\n'.join('  ' + d for d in done)); print(f'戻す前のファイル: {kept}'); return
    if not a.pairs or len(a.pairs) % 2: p.error('「見本の絵（か範囲のファイル）」と「いまの絵」を、組にして渡す')
    for f in a.file:
        if not Path(f).exists(): p.error(f'--file のファイルが無い: {f}')
    seen = {}; rows, pics, maps, gaps = run(list(zip(a.pairs[::2], a.pairs[1::2])), a.align, seen, a.depth); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    log = out / 'history.json'; past = json.loads(log.read_text('utf-8')) if log.exists() else []
    for r in rows:      # 同じ物さしで量った、いちばん新しい点
        r['before'] = next(({k: q[k] for k in ('shape', 'color')} for h in reversed(past) for q in h['rows'] if (q['view'], q['name'], q['ruler']) == (r['view'], r['name'], r['ruler'])), None)
    shifts = [dict(now=Path(k[1]).name, fixed=a.align, **d) for k, d in seen.items()]      # 絵全体のずれ
    slim = [{k: r[k] for k in ('view', 'whole', 'name', 'area', 'shape', 'color', 'ruler', 'plain') if k in r} for r in rows]; verdict = K.settle(out, slim, a.pairs[1::2], a.file, a.note, any(s['off'] and not a.align for s in shifts))
    past.append(dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), note=a.note, judge=verdict['state'], shifts=shifts, rows=slim)); verdict['stop'] = K.stop(past, rows, a.goal, a.limit, a.patience)
    if (verdict['stop'] or '').startswith('目標') and any(g.get('depth', {}).get('list') for g in gaps.values()): verdict['stop'] += '。ただし、奥行きの違う所が残っている'
    log.write_text(json.dumps(past, ensure_ascii=False, indent=1), 'utf-8'); (out / 'scores.json').write_text(json.dumps(dict(note=a.note, judge=verdict, shifts=shifts, depth={k: dict(mean=g['depth']['mean'], list=[dict(s, area=round(s['area'], 5), what=D.words(s)) for s in g['depth']['list']]) for k, g in gaps.items() if 'depth' in g}, spots={k: [dict(s, area=round(s['area'], 5), **{n: round(s[n], 1) for n in ('gap', 'light', 'red', 'yellow')}, what=S.words(s)) for s in g['list']] for k, g in gaps.items()}, rows=rows), ensure_ascii=False, indent=1), 'utf-8')
    says = talk(verdict, K.read(out), a); R.write(out, rows, pics, maps, gaps, a.note, past, says); ok = lambda r: round(M.points(r) or 0) >= r['goal']; view = None
    for r in sorted(rows, key=lambda r: (r['view'], M.points(r) or 0)):
        if r['view'] != view: view = r['view']; print(f'\n{view}' + (f'  全体 {R.total(rows, view)}' if view in maps else ''))
        word = [f"{n} {R.change(r, k)}" for k, n in (('shape', '形'), ('color', '色')) if r[k] is not None]
        print(f"  {'合格' if ok(r) else '　　'} {r['name']}  {'  '.join(word)}" + (f"\n        {'、'.join(r['advice'])}" if r['advice'] else ''))
    for v, g in gaps.items():
        if g['list']: print(f'\n{v}  見本との色の差が大きい所（大きい順。点には数えない）')
        for s in g['list'][:5]: print(f"  {s['rank']} {S.where(s)}  {S.words(s)}")
        if 'depth' in g: print(f"\n{v}  奥行き（AIの推定。点には数えない）" + ('' if g['depth']['list'] else '  大きな違いは見つからない'))
        for s in g.get('depth', {}).get('list', []): print(f"  {s['name']}  {D.words(s)}")
    print(f"\n{sum(map(ok, rows))} / {len(rows)} か所が合格。見る物: {out / 'index.html'}")
    for s in shifts:
        if a.align: print(f"位置合わせ: {s['now']} は、見本から {A.words(s)} だった。直してから量った")
        elif s['off']: print(f"\n注意: {s['now']} は、絵全体が見本からずれている（{A.words(s)}）。位置のずれのせいで、点が低く出ていることがある。\n      部品を直す前に、カメラを直して描き直す（README の「位置のずれを直す」）。描き直せない絵なら --align を付けて量る。")
    print('\n' + '\n'.join(says))
    sys.exit(1 if a.strict and not all(map(ok, rows)) else 0)


if __name__ == '__main__': main()
