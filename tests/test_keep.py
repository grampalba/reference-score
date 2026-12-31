"""python3 -m unittest discover -s tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from refscore import keep as K  # noqa: E402


def rows(front, side=80, ear=None, ruler='a'):
    """正面（2か所）と横（1か所）と、囲んだ耳の点"""
    one = lambda v, n, p, whole=True: dict(view=v, whole=whole, name=n, area=.1, shape=float(p), color=99., ruler=ruler, goal=90)
    return [one('正面', '髪', front[0]), one('正面', '顔', front[1]), one('横', '髪', side)] + ([one('正面（囲んだ場所）', '耳', ear, False)] if ear is not None else [])


class Keep(unittest.TestCase):
    def test_one_view_getting_worse_fails_even_if_another_gets_better(self): self.assertEqual(K.judge(rows((90, 90), 77), rows((70, 70), 80))[0], '不合格')

    def test_automatic_place_only_warns(self):
        state, _, down = K.judge(rows((95, 70)), rows((70, 80))); self.assertEqual(state, '採用'); self.assertEqual(down, ['正面の顔 80 → 70点'])

    def test_marked_place_fails(self): self.assertEqual(K.judge(rows((90, 90), ear=70), rows((70, 70), ear=80))[0], '不合格')

    def test_small_change_is_flat(self): self.assertEqual(K.judge(rows((70.5, 70)), rows((70, 70)))[0], '横ばい')

    def test_stops(self):
        log = lambda *s: [dict(judge=q) for q in s]; low, high = rows((70, 70)), rows((95, 92), 91)
        self.assertIsNone(K.stop(log('最初', '不合格', '採用', '横ばい', '不合格'), low, 90, 30, 5)); self.assertIn('3回続けて', K.stop(log('最初', '採用', '不合格', '保留', '横ばい', '不合格'), low, 90, 30, 3))
        self.assertIn('上限', K.stop(log(*['最初'] + ['採用'] * 3), low, 90, 4, 5)); self.assertIn('目標', K.stop(log('最初', '採用'), high, 90, 30, 5)); self.assertIsNone(K.stop(log('最初', '不合格'), high, 90, 30, 5))

    def test_holds_when_shifted_or_same_as_reference_or_fewer_views(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'a.png'; p.write_text('絵'); put = lambda r, off=False: K.settle(t, r, [p], [], '', off)['state']; perfect = [dict(r, shape=100., color=100.) for r in rows((0, 0))]
            self.assertEqual([put(rows((70, 70)), True), put(perfect)], ['保留', '保留']); self.assertEqual(K.boxes(t), []); self.assertEqual([put(rows((70, 70))), put(rows((90, 90))[:2])], ['最初', '保留'])
            self.assertEqual([put(rows((60, 60), ruler='b')), put(rows((70, 70), ear=80))], ['最初', '最初']); self.assertEqual(len(K.boxes(t)), 3)      # 見本が変わっても、場所を増やしても、前の良い版は消さない

    def test_measuring_two_things_in_turn_does_not_mix_them(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'a.png'; p.write_text('絵'); whole, ear = (lambda n: rows((n, n))), (lambda n: rows((0, 0), ear=n)[-1:]); self.assertEqual([K.settle(t, r, [p], [], '', False)['state'] for r in (whole(70), ear(70), whole(60), ear(80), whole(80))], ['最初', '最初', '不合格', '採用', '採用'])

    def test_forgetting_the_file_keeps_the_best(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); p, f = t / 'a.png', t / 'chara.blend'; p.write_text('絵'); f.write_text('1'); K.settle(t, rows((70, 70)), [p], [f], '', False); v = K.settle(t, rows((90, 90)), [p], [], '', False)
            self.assertEqual(v['state'], '保留'); self.assertEqual([q.read_text() for q in (t / 'best').rglob('*chara.blend')], ['1']); self.assertEqual(K.settle(t, rows((90, 90)), [p], [f], '', False)['state'], '採用')

    def test_other_files_keep_the_old_ones(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); p, a, b = t / 'a.png', t / 'v1.blend', t / 'v2.blend'; p.write_text('絵'); a.write_text('1'); b.write_text('2'); K.settle(t, rows((70, 70)), [p], [a, b], '', False)
            self.assertEqual(K.settle(t, rows((90, 90)), [p], [a, a], '', False)['state'], '保留')      # 同じ物を2回渡しても、2個とは数えない
            a.write_text('3'); c = t / 'v3.blend'; c.write_text('4'); self.assertEqual(K.settle(t, rows((90, 90)), [p], [a, c], '', False)['state'], '採用'); self.assertEqual(sorted(q.read_text() for q in (t / 'best').rglob('*.blend')), ['1', '2', '3', '4']); self.assertEqual(len(K.boxes(t)), 1)

    def test_any_picture_name_works(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'a.png'; p.write_text('絵'); put = lambda n: K.settle(t, [dict(r, view='前の版') for r in rows((n, n))[:2]], [p], [], '', False)['state']; self.assertEqual([put(90), put(55)], ['最初', '不合格'])

    def test_back_goes_to_the_named_version(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t).resolve(); p, f = t / 'a.png', t / 'a.blend'; p.write_text('絵'); whole, ear = rows((70, 70)), rows((0, 0), ear=70)[-1:]; box = []
            for text, r in (('全体', whole), ('耳', ear)): f.write_text(text); box.append(K.settle(t, r, [p], [f], '', False)['box'])
            K.back(t, [f]); self.assertEqual(f.read_text(), '耳'); K.back(t, [f], box[0]); self.assertEqual(f.read_text(), '全体'); self.assertRaises(SystemExit, K.back, t, [f], 'none')

    def test_only_touches_what_it_made(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); p = t / 'a.png'; p.write_text('絵'); (t / 'best').mkdir(); (t / 'best/memo.txt').write_text('大事'); K.settle(t, rows((70, 70)), [p], [], '', False); box = K.boxes(t)[0][0]; (box / 'mine.txt').write_text('大事2'); K.settle(t, rows((90, 90)), [p], [], '', False)
            self.assertEqual((t / 'best/memo.txt').read_text(), '大事'); self.assertEqual([q.read_text() for q in (t / 'best').rglob('mine.txt')], ['大事2']); self.assertEqual(len(K.boxes(t)), 1)

    def test_back_never_writes_where_it_was_not_told(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t).resolve(); p, f, other = t / 'a.png', t / 'chara.blend', t / 'other.txt'; p.write_text('絵'); f.write_text('1'); other.write_text('大事'); K.settle(t, rows((70, 70)), [p], [f], '', False); f.write_text('2'); note = K.boxes(t)[0][0] / 'best.json'; good = note.read_text('utf-8')
            for files in ([], [other]): self.assertRaises(SystemExit, K.back, t, files)      # 名前を渡さない時と、残していないファイル
            d = json.loads(good); d['files'][0]['path'] = str(other); note.write_text(json.dumps(d), 'utf-8'); self.assertRaises(SystemExit, K.back, t, [f])      # 記録の戻し先が書きかえられている
            d = json.loads(good); d['files'][0]['copy'] = '../../other.txt'; note.write_text(json.dumps(d), 'utf-8'); self.assertRaises(SystemExit, K.back, t, [f])      # 記録の写しの場所が書きかえられている
            note.write_text(good, 'utf-8'); f.unlink(); f.mkdir(); (f / 'x').write_text('大事'); self.assertRaises(SystemExit, K.back, t, [f]); self.assertEqual((f / 'x').read_text(), '大事'); (f / 'x').unlink(); f.rmdir()      # ファイルだった所が、フォルダになっている
            self.assertEqual(other.read_text(), '大事'); f.write_text('3'); K.back(t, [f]); self.assertEqual(f.read_text(), '1'); self.assertEqual([q.read_text() for q in (t / 'undone').rglob('*chara.blend')], ['3']); self.assertEqual(list(t.glob('.chara*')), [])

    def test_back_leaves_everything_when_one_of_two_fails(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t).resolve(); p, f, g = t / 'a.png', t / 'a.blend', t / 'b.txt'; p.write_text('絵'); f.write_text('1'); g.write_text('1'); K.settle(t, rows((70, 70)), [p], [f, g], '', False); f.write_text('2'); g.write_text('2'); real = K.os.replace; n = []
            def broken(a, b):
                n.append(b)
                if len(n) == 2: raise OSError('ディスクがいっぱい')
                return real(a, b)
            K.os.replace = broken
            try: self.assertRaises(SystemExit, K.back, t, [f, g])
            finally: K.os.replace = real
            self.assertEqual([f.read_text(), g.read_text()], ['2', '2']); self.assertEqual([q for q in t.iterdir() if q.name.startswith('.')], [])

    def test_command_keeps_the_best_and_brings_it_back(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); made = t / 'chara.txt'; run = lambda *a, out='r': subprocess.run([sys.executable, 'score.py', *a, '--out', str(t / out)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
            for text, shot, state in (('1', 'before', '最初'), ('2', 'after', '採用'), ('3', 'before', '不合格')):
                made.write_text(text); q = run('samples/ref.jpg', f'samples/{shot}.jpg', '--file', str(made)); self.assertEqual(q.returncode, 0, q.stderr); self.assertIn('判定: ' + state, q.stdout); self.assertEqual(json.loads((t / 'r/scores.json').read_text('utf-8'))['judge']['state'], state)
            self.assertIn(f'--back --file {made.resolve()} --box ref-', q.stdout); self.assertEqual(run('--back', '--file', str(made)).returncode, 0); self.assertEqual(made.read_text(), '2'); self.assertEqual([p.read_text() for p in (t / 'r/undone').rglob('*chara.txt')], ['3']); self.assertEqual(next((t / 'r/best').rglob('1_after.jpg')).read_bytes(), (ROOT / 'samples/after.jpg').read_bytes())
            (t / 'site').mkdir(); (t / 'site/index.html').write_text('大事'); (t / 'site/history.json').write_text('[]'); q = run('samples/ref.jpg', 'samples/after.jpg', out='site'); self.assertNotEqual(q.returncode, 0); self.assertEqual((t / 'site/index.html').read_text(), '大事')      # ほかの物が入っているフォルダには書かない
            self.assertNotEqual(run('samples/ref.jpg', 'samples/after.jpg', '--file', str(t)).returncode, 0)
            (t / 'r/history.json').unlink(); (t / 'r/over/list.json').write_text('{'); q = run('samples/ref.jpg', 'samples/after.jpg'); self.assertEqual(q.returncode, 0, q.stderr)      # 1回目が途中で止まった後や、記録がこわれた後でも使える

    def test_never_points_back_to_the_folder_it_was_copied_from(self):
        import shutil
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'v1').mkdir(); run = lambda d, shot: subprocess.run([sys.executable, str(ROOT / 'score.py'), str(ROOT / 'samples/ref.jpg'), str(ROOT / f'samples/{shot}.jpg'), '--file', 'k.blend'], cwd=t / d, capture_output=True, text=True, encoding='utf-8').stdout
            (t / 'v1/k.blend').write_text('1'); run('v1', 'after'); shutil.copytree(t / 'v1', t / 'v2'); q = run('v2', 'before'); self.assertIn('判定: 不合格', q); self.assertNotIn('--back', q); self.assertIn('自分でコピー', q); self.assertIn('--back --file k.blend', run('v1', 'before'))

    def test_input_from_others(self):
        import score
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'a').mkdir(); (t / 'b').mkdir(); (t / 'a/ref.png').write_text('絵'); area = dict(name='耳', points=[[0, 0], [9, 0], [9, 9]], part=['#765e3d']); s = t / 'a/ref.json'
            area['other'] = ['#ffffff']
            def read(**k): s.write_text(json.dumps(dict(dict(ref='ref.png', areas=[area]), **k)), 'utf-8'); return score.areas(s)
            self.assertEqual(read()[0], t / 'a/ref.png')
            for bad in (dict(ref='../secret.png'), dict(ref='none.png'), dict(areas=[]), dict(areas=[dict(area, part=['url(http://x)'])]), dict(areas=[dict(area, points=[[0, 0]])]), dict(areas=[dict(area, blur=9999)]), dict(areas=[dict(area, other=[])]), dict(areas=[dict(area, blur=0)]), dict(areas=[area, area]), {'pass': '90'}, {'pass': True}): self.assertRaises(SystemExit, read, **bad)
            self.assertEqual(score.titles(['front/ref.png', 'side/ref.png', 'x.png', 'x.json']), ['front_ref', 'side_ref', 'x', 'x']); self.assertRaises(SystemExit, score.titles, ['a/ref.png', 'a/ref.jpg'])

    def test_reads_phone_and_16bit_pictures(self):
        import numpy as np
        from PIL import Image

        import score
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); exif = Image.Exif(); exif[274] = 6; Image.new('RGB', (40, 20), 'red').save(t / 'a.jpg', exif=exif); self.assertEqual(score.picture(t / 'a.jpg').size, (20, 40)); Image.fromarray(np.full((9, 9), 0x8080, 'u2')).save(t / 'b.png'); self.assertEqual(score.picture(t / 'b.png').getpixel((4, 4)), (128, 128, 128))
            (t / 'c.png').write_text('絵ではない'); self.assertRaises(SystemExit, score.picture, t / 'c.png'); self.assertRaises(SystemExit, score.picture, t / 'none.png')


if __name__ == '__main__': unittest.main()
