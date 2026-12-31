"""直す前の、いちばん良い版とくらべて、採用か不合格かを決める。いちばん良い版を残し、戻せるようにし、いつ止めるかを知らせる

不合格にするのは、向きごとの全体の点か、自分で囲んだ場所の点が下がった時だけ。自動で分けた場所は、1か所を直すと
まわりも動くので、下がっても知らせるだけにする（作者の版の並びでは、1か所の5点の下がりで不合格にすると、良くなった版まで、ほとんど全部はじいた）"""
import json
import shutil
import time
from pathlib import Path

from refscore.measure import points
from refscore.whole import mean

ALL = 1             # 向きごとの全体の点が、これだけ下がったら不合格、上がったら採用。無害な変化（圧縮、ざらつき、1画素のずれ）では、0.8点までしか動かなかった
ONE = 5             # 場所の点が、これだけ動いたら、本当に変わったとみなす。無害な変化では、3.8点までしか動かなかった

mark = lambda rows: {(r['view'], r['name'], r['ruler']) for r in rows}
views = lambda rows: list(dict.fromkeys(r['view'] for r in rows))


def judge(rows, best):
    """返すのは、決まりと、その理由と、下がった場所。best は、いちばん良い版の点の一覧"""
    old = {(r['view'], r['name']): r for r in best}; pair = [(r, points(old[r['view'], r['name']]), points(r)) for r in rows]; pair = [(r, a, b) for r, a, b in pair if a is not None and b is not None]; bad, good, sums = [], [], []
    for v in views(rows):
        q = [r for r in rows if r['view'] == v]
        if not q[0]['whole']: continue
        a, b = mean([r for r in best if r['view'] == v]), mean(q); sums.append(b - a)
        if b - a <= -ALL: bad.append(f'{v}の全体 {a:.1f} → {b:.1f}点')
        if b - a >= ALL: good.append(f'{v}の全体 {a:.1f} → {b:.1f}点')
    down = sorted(((b - a, r, f"{r['view']}の{r['name']} {a:.0f} → {b:.0f}点") for r, a, b in pair if b - a <= -ONE and not r.get('plain')), key=lambda q: q[0]); up = [f"{r['view']}の{r['name']} {a:.0f} → {b:.0f}点" for r, a, b in sorted(pair, key=lambda q: q[1] - q[2]) if b - a >= ONE and not r.get('plain')]
    bad += [w for _, r, w in down if not r['whole']]; down = [w for _, r, w in down if r['whole']]
    if bad: return '不合格', bad, down
    if good or up and sum(sums) >= 0: return '採用', good or up[:3], down
    return '横ばい', [], down


def settle(out, rows, shots, files, note, off):
    """いまの版をくらべて、良くなっていれば out/best/ に残す。off は、絵全体の位置がずれているか"""
    home, best = Path(out) / 'best', read(out); moved = None
    if all(r[k] in (None, 100) for r in rows for k in ('shape', 'color')): return dict(state='保留', why=['見本と同じ絵を量ったので、いちばん良い版としては残さない'], down=[])
    if off: return dict(state='保留', why=['絵全体の位置がずれている。先に位置を直す'], down=[])
    if best and mark(best['rows']) != mark(rows):
        if mark(best['rows']) & mark(rows): return dict(state='保留', why=[f"いちばん良い版とは、量った向きや場所がちがう（良い版: {'、'.join(views(best['rows']))}）。同じ組み合わせで量る"], down=[])
        moved = Path(out) / time.strftime('best-%Y%m%d-%H%M%S'); home.rename(moved); best = None      # 見本や範囲が変わった。前の良い版は、別の名前で残す
    state, why, down = judge(rows, best['rows']) if best else ('最初', [f'前の良い版は、見本か範囲がちがうので、{moved} へ移した'] if moved else [], [])
    if state in ('最初', '採用'): save(home, rows, shots, files, note)
    return dict(state=state, why=why, down=down)


def read(out): p = Path(out) / 'best/best.json'; return json.loads(p.read_text('utf-8')) if p.exists() else None


def copy(a, b): shutil.copytree(a, b) if Path(a).is_dir() else shutil.copy2(a, b)


def save(home, rows, shots, files, note):
    new = home.with_name('best.new'); shutil.rmtree(new, ignore_errors=True); new.mkdir(parents=True); kept = {}
    for kind, q in (('shots', shots), ('files', files)):
        kept[kind] = [dict(path=str(Path(p).resolve()), copy=f'{kind}/{i + 1}_{Path(p).name}') for i, p in enumerate(q)]; (new / kind).mkdir()
        for k in kept[kind]: copy(k['path'], new / k['copy'])
    (new / 'best.json').write_text(json.dumps(dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), note=note, **kept, rows=rows), ensure_ascii=False, indent=1), 'utf-8')
    if home.exists(): shutil.rmtree(home)      # 写し終えてから、入れ替える
    new.rename(home)


def back(out):
    """--file で渡されたファイルを、いちばん良い版へ戻す。戻す前のファイルは out/undone/ に残す"""
    best = read(out)
    if not best: raise SystemExit(f'戻す版が無い: {Path(out) / "best"}')
    if not best['files']: raise SystemExit(f"残してあるのは絵だけ: {Path(out) / 'best/shots'}\n作るのに使ったファイルも戻したい時は、点をつける時に --file キャラ.blend のように渡しておく")
    keep = Path(out) / time.strftime('undone/%Y%m%d-%H%M%S'); keep.mkdir(parents=True); done = []
    for k in best['files']:
        p, src = Path(k['path']), Path(out) / 'best' / k['copy']
        if p.exists(): copy(p, keep / src.name)
        if p.is_dir(): shutil.rmtree(p)
        p.parent.mkdir(parents=True, exist_ok=True); copy(src, p); done.append(str(p))
    return best, done, keep


def stop(past, rows, goal, limit, patience):
    """止める理由。続けてよければ None。past は、いまの回まで入った、これまでの記録"""
    start = max((i for i, h in enumerate(past) if h.get('judge') == '最初'), default=None)
    if start is None: return None
    run = past[start:]; state = [h.get('judge') for h in run if h.get('judge') != '保留']; idle = len(state) - 1 - max(i for i, s in enumerate(state) if s in ('最初', '採用'))
    if run[-1].get('judge') not in ('保留', '不合格') and all(round(mean([r for r in rows if r['view'] == v])) >= goal if whole else all(round(points(r) or 0) >= r['goal'] for r in rows if r['view'] == v) for v, whole in {r['view']: r['whole'] for r in rows}.items()): return f'目標に届いた（全体{goal}点以上）。見本と並べて、目で確かめる'
    if len(run) >= limit: return f'{len(run)}回直した（上限は{limit}回）'
    if idle >= patience: return f'{idle}回続けて、いちばん良い版を超えていない。同じ直し方をやめる'
    return None
