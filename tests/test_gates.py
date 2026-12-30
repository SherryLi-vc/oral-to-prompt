"""Offline CLI regression tests. Expectations are independent of production constants."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'scripts/fixtures/testdata'
ZH = (DATA / 'v4_english_teacher_ok.md').read_text(encoding='utf-8')
BAD = (DATA / 'v4_english_teacher_meta_bad.md').read_text(encoding='utf-8')
EN = (ROOT / 'docs/examples/06-english-heading-set.md').read_text(
    encoding='utf-8').split('```markdown\n')[1].split('```')[0]
ZEND = '回答前先核对：是否覆盖具体需求且未编造。'
EEND = 'Think carefully before answering: cover the specific requirements without inventing facts.'
USER = ['--user-utterance', '写一个关于英语老师的提示词']
LOCKED = USER + ['--clarify-state', 'clarified', '--fork-label', 'AI英语私教']


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / 'scripts' / script), *args],
                          capture_output=True, text=True, timeout=10)


class GateCase(unittest.TestCase):
    def gate(self, draft=ZH, args=LOCKED):
        with tempfile.TemporaryDirectory() as directory:
            if draft is None:
                mode = ['pre-research']
            else:
                path = Path(directory) / 'draft.md'
                path.write_text(draft, encoding='utf-8')
                mode = ['text-only', '--draft-file', str(path)]
            result = run('gate_final.py', '--mode', *mode, *args)
        data = json.loads(result.stdout)
        self.assertEqual(data['mode'], mode[0])
        self.assertEqual(result.returncode, 0 if data['ok'] else 1)
        self.assertEqual(bool(data['reasons']), not data['ok'])
        self.assertEqual(bool(result.stderr), not data['ok'])
        if draft is not None:
            self.assertEqual(set(data['results']),
                             {'six_sections', 'background_meta', 'checklist', 'clarify'})
        return data

    def reject(self, draft, key, clue='', args=LOCKED):
        data = self.gate(draft, args)
        self.assertFalse(data['ok'], 'unexpected acceptance')
        self.assertFalse(data['results'][key]['ok'])
        self.assertIn(clue, ' '.join(data['results'][key]['reason']))


class Regression(GateCase):
    def test_01_pending(self):
        self.reject(None, 'clarify', args=USER)

    def test_03_valid(self):
        self.assertTrue(self.gate()['ok'])

    def test_04_meta(self):
        self.reject(BAD, 'background_meta')

    def test_06_empty_goal(self):
        self.reject(ZH.replace('帮助学习者提升日常英语表达能力与交流信心。', '  '),
                    'six_sections', '总体目标')

    def test_07_extra_after_ending(self):
        self.reject(ZH + '\n额外内容', 'checklist', '收尾')

    def test_08_auto_wrong_ending(self):
        self.reject(ZH.replace(ZEND, EEND), 'checklist', '收尾')

    def test_10_recipient(self):
        self.reject(ZH.replace('成人', '[收件人]'), 'checklist', '收件人')

    def test_empty_each_section(self):
        for block in ZH.split('\n\n'):
            heading = block.splitlines()[0]
            with self.subTest(heading=heading):
                self.reject(ZH.replace(block, heading + '\n \t\n'), 'six_sections', heading[2:])

    def test_english_skip(self):
        self.assertTrue(self.gate(EN, ['--clarify-state', 'skipped'])['ok'])

    def test_skip_without_request(self):
        self.reject(ZH, 'checklist', '须索取', USER + ['--clarify-state', 'skipped'])

    def test_english_auto_wrong_ending(self):
        self.reject(EN.replace(EEND, ZEND), 'checklist', '收尾', ['--clarify-state', 'not_needed'])

    def test_ending_in_wrong_section(self):
        self.reject(ZH.replace(ZEND, '').replace('友好', ZEND + '\n友好'), 'checklist', '收尾')

    def test_inline_suffix(self):
        self.reject(ZH.rstrip() + '再加一句', 'checklist', '收尾')

    def test_plain_ending_crlf(self):
        self.assertTrue(self.gate(ZH.replace('- ' + ZEND, ZEND).replace('\n', '\r\n') + '  \n')['ok'])

    def test_subject(self):
        self.reject(ZH.replace('成人', '{主题}'), 'checklist', '主题')

    def test_legitimate_brackets(self):
        text = '[收件人](https://example.org) [重点] [0,1] {"key": 1} [主题][ref]\n[ref]: /path'
        self.assertTrue(self.gate(ZH.replace('友好', text + '\n友好'))['ok'])

    def test_extra_heading(self):
        self.reject(ZH + '\n# 附录\n正文', 'six_sections')

    def test_mixed_heading(self):
        self.reject(ZH.replace('# 任务背景', '# Background'), 'six_sections')

    def test_order(self):
        self.reject(ZH.replace('任务背景', 'TMP').replace('总体目标', '任务背景')
                    .replace('TMP', '总体目标'), 'six_sections')

    def test_explicit_language(self):
        self.reject(ZH, 'six_sections', args=LOCKED + ['--lang', 'en'])

    def test_missing_file(self):
        result = run('gate_final.py', '--mode', 'final')
        self.assertEqual(result.returncode, 2)
        self.assertIn('--draft-file', result.stderr)

    def test_english_teacher(self):
        for role in ['English teacher', 'ENGLISH TEACHER', '英语老师']:
            with self.subTest(role=role):
                result = run('fork_clarify.py', role)
                self.assertEqual(result.returncode, 0)
                self.assertIn('AI 英语私教', result.stdout)
