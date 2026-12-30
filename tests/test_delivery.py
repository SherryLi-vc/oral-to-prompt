"""Black-box tests with invented, offline source excerpts."""
import json
import tempfile
import unittest
from pathlib import Path

from test_gates import ZH, EN, run


class Delivery(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.record = dict(version=1, request_id='demo', lang='zh', clarify_state='clarified',
                           fork_label='AI英语私教', evidence='我选AI英语私教',
                           research='no_search', missing_items=[])
        self.source = '我选AI英语私教，练日常口语'
        self.draft = ZH
        self.bundle = {
            'sources': {'a': {'url': 'https://example.org/a', 'publisher': 'A',
                              'excerpt': '纠错时应提供自然替代表达。'}},
            'claims': [{'section': '角色定位', 'text': '提供自然替代表达', 'kind': 'source',
                        'refs': {'a': '提供自然替代表达'}}]}

    def save(self, name, value):
        path = self.dir / name
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding='utf-8')
        return str(path)

    def gate(self, code, mode='final', evidence=None, review=None):
        args = ['--mode', mode, '--meta-file', self.save('record', self.record),
                '--user-utterance-file', self.save('source', self.source),
                '--receipt-file', str(self.dir / 'receipt')]
        if mode == 'final':
            args.extend(['--draft-file', self.save('draft', self.draft)])
        for key, value in [('evidence', evidence), ('review', review)]:
            if value is not None:
                args.extend(['--'+key+'-file', self.save(key, value)])
        r = run('gate_final.py', *args)
        self.assertEqual(r.returncode, code, r.stderr + r.stdout)
        d = json.loads(r.stdout)
        self.assertEqual(d['delivery_allowed'], code == 0 and mode == 'final')
        return d['results'].get('assurance', {})

    def start(self, research=False):
        if research:
            self.record['research'] = 'run'
        self.gate(0, 'pre-research')

    def approval(self, result):
        return dict(review_id=result['review_id'], reviewer='example reviewer', decision='approve',
                    checks=['intent', 'role', 'sources', 'coverage'])

    def test_mentioned_role_is_not_identity(self):
        self.start()
        for phrase in ('你是AI英语私教的招聘经理', '你负责培训AI英语私教', '候选人包括AI英语私教'):
            self.draft = ZH.replace('你是 AI 英语私教', phrase)
            self.assertEqual(self.gate(1)['role'], 'review')

    def test_no_approval_for_explicit_denial(self):
        self.start()
        self.draft = ZH.replace('你是 AI 英语私教', '你不是一名AI英语私教')
        self.assertFalse(self.gate(1)['review_id'])

    def test_skipped_facts_need_user_quote(self):
        self.start()
        fact = dict(section='任务背景', text='成人', kind='user', refs={})
        self.assertFalse(self.gate(1, evidence=dict(sources={}, claims=[fact]))['review_id'])

    def test_review_null(self):
        self.start()
        r = run('gate_final.py', '--mode', 'final', '--meta-file', self.save('record', self.record),
                '--user-utterance', self.source, '--receipt-file', str(self.dir / 'receipt'),
                '--draft-file', self.save('draft', self.draft), '--review-file', self.save('review','null'))
        self.assertEqual(r.returncode, 2)

    def test_role_conflict_in_background(self):
        self.source = '我选学校班主任'
        self.record.update(fork_label='学校班主任', evidence=self.source)
        self.draft = ZH.replace('AI 英语私教', '学校班主任')
        self.start()
        self.assertFalse(self.gate(1)['review_id'])

    def test_inference_fallback(self):
        self.source += '。同意使用推断。'
        self.record.update(research='inference_only', evidence='同意使用推断')
        self.start()
        self.gate(1)
        claim = dict(kind='inference', section='输出风格', text='友好', refs={})
        bundle = dict(sources={}, claims=[claim])
        result = self.gate(1, evidence=bundle)
        self.assertEqual(result['inference_percent'], 100)
        self.gate(0, evidence=bundle, review=self.approval(result))

    def test_role_denial(self):
        self.start()
        self.draft = ZH.replace('你是 AI 英语私教', '你不是 AI 英语私教')
        self.assertIn('角色', str(self.gate(1)['reason']))

    def test_english_denial(self):
        self.source = 'I choose an English teacher'
        self.record.update(lang='en', fork_label='English teacher', evidence='English teacher')
        self.draft = EN.replace('You are a', 'You are not an English teacher. You are a')
        self.start()
        self.assertIn('角色', str(self.gate(1)['reason']))

    def test_synonym_needs_bound_review(self):
        self.start()
        self.draft = ZH.replace('AI 英语私教', '一对一智能英语教练')
        review = self.approval(self.gate(1))
        self.gate(0, review=review)
        self.draft = self.draft.replace('成人', '儿童')
        self.gate(1, review=review)

    def test_no_search_rejects_external_source(self):
        self.start()
        self.gate(1, evidence=self.bundle)

    def test_research_requires_bundle(self):
        self.start(True)
        self.assertIn('证据', str(self.gate(1)['reason']))

    def test_bound_approval(self):
        self.start(True)
        review = self.approval(self.gate(1, evidence=self.bundle))
        self.gate(1, evidence=self.bundle, review=dict(review, decision='reject'))
        self.gate(1, evidence=self.bundle, review=dict(review, checks=['intent']))
        self.gate(0, evidence=self.bundle, review=review)
        self.bundle['sources']['a']['excerpt'] += '附加信息'
        self.gate(1, evidence=self.bundle, review=review)

    def test_untraceable(self):
        self.start(True)
        for field, value in [('text','不存在'), ('refs',{'a':'凭空捏造'}),
                             ('refs',{'z':'无出处'}), ('section','任务背景'), ('kind','user')]:
            with self.subTest(field=field):
                claim = dict(self.bundle['claims'][0], **{field:value})
                result = self.gate(1, evidence=dict(self.bundle, claims=[claim]))
                self.assertFalse(result['review_id'])

    def test_synthesis(self):
        self.start(True)
        a = self.bundle['sources']['a']
        claim = self.bundle['claims'][0]
        claim.update(kind='synthesis', refs=dict(claim['refs'], b='自然替代表达'))
        b = dict(a, url='https://example.net/b')
        self.bundle['sources']['b'] = b
        self.assertFalse(self.gate(1, evidence=self.bundle)['review_id'])
        b.update(publisher='B')
        self.assertFalse(self.gate(1, evidence=self.bundle)['review_id'])
        b.update(excerpt='教师给出自然替代表达的示例。')
        self.assertTrue(self.gate(1, evidence=self.bundle)['review_id'])

    def test_inference_warning(self):
        self.start(True)
        self.bundle['claims'].append(dict(kind='inference', section='输出风格', text='友好', refs={}))
        result = self.gate(1, evidence=self.bundle)
        self.assertEqual(result['inference_percent'], 50)
        self.assertTrue(result['warnings'])

    def test_bad_evidence(self):
        self.start(True)
        for value in [[], {}, {'sources':{},'claims':[]}, dict(self.bundle, claims=[None])]:
            self.assertFalse(self.gate(1, evidence=value)['review_id'])


class Renderer(unittest.TestCase):
    def render(self, document, lang, change=None):
        import re
        keys = ['role','background','objective','requirements','style','constraints']
        parts = re.split(r'^# .*\n', document, flags=re.M)[1:]
        fields = dict(zip(keys, (v.strip() for v in parts)))
        fields['constraints'] = fields['constraints'].rsplit('\n',1)[0]
        if change:
            fields.update(change)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'parts.json'
            p.write_text(json.dumps(fields))
            return run('render.py','--lang',lang,'--input',str(p))

    def test_roundtrip(self):
        for document, lang in [(ZH,'zh'), (EN,'en')]:
            r = self.render(document, lang)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), document.strip())

    def test_invalid_input(self):
        for change in [{'style':' '}, {'other':'extra'}, {'role':'x\n# Extra'}, {'role':'```'}]:
            r = self.render(ZH,'zh',change)
            self.assertEqual(r.returncode, 1)
            self.assertFalse(r.stdout)
