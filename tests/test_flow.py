"""End-to-end workflow requirements, tested through public CLI only."""
import json
from pathlib import Path
import tempfile
import unittest

from test_gates import DATA, EN, USER, run

DRAFT = ['--draft-file', str(DATA / 'v4_english_teacher_ok.md')]
SOURCE = '写一个关于英语老师的提示词。\n我选AI英语私教，教成人口语。'


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.meta = self.root / 'request.json'
        self.receipt = self.root / 'decision.json'
        self.source = self.root / 'input.txt'
        self.source.write_text(SOURCE, encoding='utf-8')
        self.record = dict(version=1, request_id='case-A', lang='zh',
                           clarify_state='clarified', fork_label='AI英语私教',
                           evidence='我选AI英语私教', research='run', missing_items=[])
        self.draft = DRAFT

    def invoke(self, code, *args):
        r = run('gate_final.py', *args)
        self.assertEqual(r.returncode, code, r.stderr + r.stdout)
        self.assertNotIn('Traceback', r.stderr)
        if code == 2:
            self.assertIn('元数据', r.stderr)
            return
        data = json.loads(r.stdout)
        self.assertEqual(data['ok'], code == 0)
        self.assertEqual(data['delivery_allowed'], code == 0 and data['mode'] == 'final')
        if code:
            self.assertTrue(data['reasons'])
        return data

    def call(self, mode='pre-research', code=0, extra=()):
        self.meta.write_text(json.dumps(self.record), encoding='utf-8')
        args = ['--mode', mode, '--meta-file', str(self.meta),
                '--user-utterance-file', str(self.source), '--receipt-file', str(self.receipt)]
        return self.invoke(code, *args, *(self.draft if mode == 'final' else []), *extra)

    def test_05_no_context(self):
        d = self.invoke(1, '--mode', 'final', *DRAFT)
        self.assertTrue(d['results']['six_sections']['ok'])
        self.assertIn('原话', str(d['reasons']))

    def test_09_bare_exemption(self):
        d = self.invoke(1, '--mode', 'pre-research', *USER, '--clarify-state', 'not_needed')
        self.assertIn('依据', str(d['reasons']))

    def test_02_confirmed(self):
        self.assertTrue(self.call()['research_allowed'])
        self.assertNotIn('成人口语', self.receipt.read_text())
        self.assertFalse(self.call('final')['research_allowed'])

    def test_only_text_never_authorizes(self):
        self.invoke(0, '--mode', 'text-only', *DRAFT)

    def test_missing_receipt(self):
        self.assertIn('回执', str(self.call('final', 1)['reasons']))

    def test_no_context_even_with_record(self):
        self.source.write_text('  ')
        self.call(code=1)
        self.assertFalse(self.receipt.exists())

    def test_pending(self):
        self.record.update(clarify_state='pending')
        self.call(code=1)
        self.assertFalse(self.receipt.exists())

    def test_exemption_must_quote_specific_context(self):
        for quote in ['', '  ', '虚构的场景', '英语老师']:
            with self.subTest(quote=quote):
                self.record.update(clarify_state='not_needed', evidence=quote)
                self.call(code=1)
                self.assertFalse(self.receipt.exists())

    def test_specific_exemption(self):
        self.record.update(clarify_state='not_needed', evidence='教成人口语')
        self.call()
        self.call('final')

    def test_wrong_confirmation(self):
        self.record.update(evidence='我选法语老师')
        self.call(code=1)

    def test_request_or_decision_changed(self):
        self.call()
        original = self.record.copy()
        for key, value in [('request_id','case-B'), ('fork_label','口语教练'),
                           ('research','provided'), ('evidence','我选AI英语私教，教成人口语。')]:
            with self.subTest(field=key):
                self.record = dict(original, **{key: value})
                self.assertIn('回执', str(self.call('final', 1)['reasons']))
        self.record = original
        self.source.write_text(SOURCE + '改需求了', encoding='utf-8')
        self.call('final', 1)

    def test_wrong_receipt(self):
        self.receipt.write_text('{}')
        self.call('final', 1)

    def test_no_overwrite(self):
        self.call()
        old = self.receipt.read_bytes()
        self.record.update(request_id='other')
        self.call(code=1)
        self.assertEqual(old, self.receipt.read_bytes())

    def test_no_search(self):
        self.source.write_text(SOURCE + '别搜', encoding='utf-8')
        self.call(code=1)
        self.record.update(research='no_search')
        self.assertFalse(self.call()['research_allowed'])
        self.call('final')

    def test_pure_task_no_extra_question(self):
        self.source.write_text('Summarize support tickets', encoding='utf-8')
        self.record.update(lang='en', clarify_state='not_needed', evidence='Summarize support tickets',
                           fork_label='', research='pure_task')
        draft = self.root / 'en.md'
        draft.write_text(EN, encoding='utf-8')
        self.assertFalse(self.call()['research_allowed'])
        self.call('final', 1)
        self.draft = ['--draft-file', str(draft)]
        self.call('final')

    def test_skip_requires_missing_items_and_no_research(self):
        self.source.write_text('Summarize support tickets. Do not ask.', encoding='utf-8')
        self.record.update(lang='en', clarify_state='skipped', evidence='Do not ask',
                           fork_label='', research='run', missing_items=['ticket source'])
        self.call(code=1)
        self.record.update(research='unresolved', missing_items=[])
        self.call(code=1)
        self.record.update(missing_items=['ticket source'])
        self.assertFalse(self.call()['research_allowed'])
        self.call('final', 1)
        draft = self.root / 'en.md'
        draft.write_text(EN, encoding='utf-8')
        self.draft = ['--draft-file', str(draft)]
        self.call('final')

    def test_conflicting_flags(self):
        for flag, value in [('--lang','en'), ('--clarify-state','skipped'), ('--fork-label','其他')]:
            with self.subTest(flag=flag):
                self.call(code=2, extra=[flag,value])

    def test_bad_metadata(self):
        original = self.record.copy()
        for key, value in [('version',True), ('version',2), ('request_id',' '),
                           ('clarify_state','unknown'), ('fork_label',[]), ('evidence',42),
                           ('lang','auto'), ('research','maybe'), ('missing_items',[None])]:
            with self.subTest(key=key):
                self.record = dict(original, **{key:value})
                self.call(code=2)
                self.assertFalse(self.receipt.exists())

    def test_clarified_requires_label(self):
        self.record.update(fork_label='')
        self.call(code=1)

    def test_exemption_without_fork(self):
        self.record.update(clarify_state='not_needed', fork_label='', evidence='写一个关于英语老师的提示词')
        self.call(code=1)

    def test_skipped_items_must_appear(self):
        self.source.write_text('Summarize support tickets. Do not ask.', encoding='utf-8')
        self.record.update(lang='en', clarify_state='skipped', evidence='Do not ask',
                           fork_label='', research='unresolved', missing_items=['customer ID'])
        self.call()
        draft = self.root / 'en.md'
        draft.write_text(EN, encoding='utf-8')
        self.draft = ['--draft-file', str(draft)]
        self.assertIn('索取', str(self.call('final', 1)['reasons']))

    @unittest.expectedFailure
    def test_11_role_drift(self):
        self.source.write_text('英语老师，确认学校班主任', encoding='utf-8')
        self.record.update(fork_label='学校班主任', evidence='确认学校班主任')
        self.call()
        self.assertFalse(self.call('final', 1)['delivery_allowed'])
