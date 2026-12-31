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

    def test_holds_when_shifted_or_same_as_reference_or_other_views(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'a.png'; p.write_text('絵'); put = lambda r, off=False: K.settle(t, r, [p], [], '', off)['state']; perfect = [dict(r, shape=100., color=100.) for r in rows((0, 0))]
            self.assertEqual([put(rows((70, 70)), True), put(perfect)], ['保留', '保留']); self.assertIsNone(K.read(t)); self.assertEqual([put(rows((70, 70))), put(rows((90, 90))[:2])], ['最初', '保留'])
            self.assertEqual(put(rows((60, 60), ruler='b')), '最初'); self.assertEqual(len(list(Path(t).glob('best-*/best.json'))), 1)      # 見本が変わっても、前の良い版は消さない

    def test_command_keeps_the_best_and_brings_it_back(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); made = t / 'chara.txt'; run = lambda *a: subprocess.run([sys.executable, 'score.py', *a, '--out', str(t / 'r')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
            for text, shot, state in (('1', 'before', '最初'), ('2', 'after', '採用'), ('3', 'before', '不合格')):
                made.write_text(text); q = run('samples/ref.jpg', f'samples/{shot}.jpg', '--file', str(made)); self.assertEqual(q.returncode, 0, q.stderr); self.assertIn('判定: ' + state, q.stdout); self.assertEqual(json.loads((t / 'r/scores.json').read_text('utf-8'))['judge']['state'], state)
            self.assertEqual(run('--back').returncode, 0); self.assertEqual(made.read_text(), '2'); self.assertEqual([p.read_text() for p in (t / 'r/undone').rglob('*chara.txt')], ['3']); self.assertEqual((t / 'r/best/shots/1_after.jpg').read_bytes(), (ROOT / 'samples/after.jpg').read_bytes())


if __name__ == '__main__': unittest.main()
