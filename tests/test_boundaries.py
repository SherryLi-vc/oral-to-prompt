"""Additional negative controls for direct and indirect exemption paths."""
import json
from pathlib import Path
import tempfile
import unittest
from test_gates import USER, run


class Boundaries(unittest.TestCase):
    def test_helper_cannot_waive_by_flag(self):
        r = run('gate_clarify.py', *USER, '--clarify-state', 'not_needed')
        self.assertEqual(r.returncode, 1)
        self.assertIn('依据', r.stderr)

    def test_generic_prompt_does_not_establish_fork(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = dict(version=1, request_id='bare', lang='zh', clarify_state='not_needed',
                          evidence=USER[1], fork_label='AI英语私教', research='run', missing_items=[])
            meta = root / 'request.json'
            for label in ['AI英语私教', '英语老师', '提示词']:
                with self.subTest(label=label):
                    receipt = root / (label + '.json')
                    record['fork_label'] = label
                    meta.write_text(json.dumps(record))
                    r = run('gate_final.py', '--mode', 'pre-research', *USER,
                            '--meta-file', str(meta), '--receipt-file', str(receipt))
                    self.assertEqual(r.returncode, 1, r.stdout)
                    self.assertIn('依据', r.stderr)
                    self.assertFalse(receipt.exists())
