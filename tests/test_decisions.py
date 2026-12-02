"""Decision facts survive the store, corrections, and installed skill boundary."""
import copy
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from mebrew.report import render
from mebrew.store import append, inspect, project, read_all
from test_mebrew import entry


def decision():
    return {'ts': '2026-12-02T14:00:00+08:00', 'phase': 'implementation',
            'decision': '使用统一记录库', 'rationale': '保留决策与议题的关联',
            'evidence': ['本条 dialogue.user'], 'result': '待验证'}


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, payload, day='2026-12-02'):
        return append(self.root, payload, str(self.root), f'{day}T14:00:00+08:00')

    def test_legacy_schema_two_projects_empty_without_rewrite(self):
        path = self.write(entry())
        raw = json.loads((self.root / path).read_text())
        raw.pop('decisions')
        (self.root / path).write_text(json.dumps(raw))
        original = (self.root / path).read_bytes()
        self.assertEqual(inspect(self.root, path)['effective']['decisions'], [])
        self.assertNotIn('决策（', render(read_all(self.root), date(2026, 12, 2)))
        self.assertEqual((self.root / path).read_bytes(), original)

    def test_decision_correction_applies_to_original_period_without_mutation(self):
        data = entry()
        data['decisions'] = [decision()]
        original_input = copy.deepcopy(data)
        path = self.write(data)
        self.assertEqual(data, original_input)
        original_bytes = (self.root / path).read_bytes()
        updated = decision()
        updated.update(result='失败，已撤回', evidence=[])
        correction = self.write({'kind': 'patch', 'target': path,
                                 'reason': '实际验证失败', 'changes': {'decisions': [updated]}},
                                day='2026-12-03')
        self.assertEqual(inspect(self.root, path)['effective']['decisions'], [updated])
        self.assertEqual((self.root / path).read_bytes(), original_bytes)
        records = read_all(self.root)
        snapshot = copy.deepcopy(records)
        text = render(records, date(2026, 12, 2))
        for expected in ('使用统一记录库', '保留决策与议题的关联', '失败，已撤回', '未提供可核查证据', correction):
            self.assertIn(expected, text)
        self.assertEqual(records, snapshot)
        self.assertIn('解决进度：none', text)

    def test_invalid_decisions_and_patches_never_append(self):
        invalid = [None, {}, ['bad'], [{}]]
        for key, value in [('ts', 'unknown'), ('ts', '2026-12-02T14:00:00'),
                           ('rationale', ''), ('decision', 3), ('phase', ''),
                           ('evidence', 'path'), ('evidence', ['']), ('result', None)]:
            item = decision()
            item[key] = value
            invalid.append([item])
        for decisions in invalid:
            with self.subTest(decisions=decisions):
                data = entry()
                data['decisions'] = decisions
                with self.assertRaises(ValueError):
                    self.write(data)
                self.assertEqual(read_all(self.root), [])
        path = self.write(entry())
        with self.assertRaises(ValueError):
            self.write({'kind': 'patch', 'target': path, 'reason': 'invalid',
                        'changes': {'decisions': [{}]}}, day='2026-12-03')
        self.assertEqual(len(read_all(self.root)), 1)

    def test_installed_skill_can_record_and_search_decisions_from_other_cwd(self):
        repo = Path(__file__).resolve().parents[1]
        codex = self.root / 'codex'
        subprocess.run([sys.executable, str(repo / 'scripts/install-skills.py'),
                        '--codex-home', str(codex), '--enable-default'], check=True, capture_output=True)
        self.assertTrue((codex / 'skills/mebrew/decision-recording.md').exists())
        runner = codex / 'skills/mebrew/scripts/run.py'
        self.assertTrue((runner.parent / 'mebrew/store.py').exists())
        self.assertFalse((runner.parent / 'bbsd').exists())
        env = dict(os.environ, MEBREW_HOME=str(self.root / 'store'))
        data = entry()
        data['decisions'] = [decision()]
        result = subprocess.run([sys.executable, str(runner), 'record', '--cwd', str(self.root)],
                                input=json.dumps(data), text=True, capture_output=True, check=True,
                                env=env, cwd=self.root)
        path = result.stdout.strip()
        found = subprocess.run([sys.executable, str(runner), 'search', '--query', '保留决策与议题的关联'],
                               text=True, capture_output=True, check=True, env=env, cwd=self.root)
        records = json.loads(found.stdout)
        self.assertEqual(records[0]['path'], path)
        self.assertEqual(records[0]['decisions'], data['decisions'])
        self.assertEqual(project(read_all(self.root / 'store'))[0]['decisions'], data['decisions'])


if __name__ == '__main__':
    unittest.main()
