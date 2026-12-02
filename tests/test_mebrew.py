import copy
import json
import os
from datetime import date
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mebrew.store import append, classify, inspect, project, read_all
from mebrew.report import render
from api.server import Handler


def entry(relation='new', previous=None):
    return {'recap': '确认目录分类', 'why': '需要区分工作和个人回顾',
            'where': {'relation': relation, 'explanation': '从目录配置问题推进到匹配规则', 'previous': previous or []},
            'done': {'progress': 'none', 'discussion': 'open', 'completed': [], 'evidence': [], 'remaining': ['实现分类']},
            'dialogue': [{'role': 'user', 'text': '按目录分类可以吗？'}, {'role': 'assistant', 'text': '可以，按最长目录匹配。'}]}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.work = self.root / 'bigai'
        self.personal = self.root / 'app'
        (self.root / 'config.json').write_text(json.dumps({'regions': {'工作': [str(self.work)], '个人': [str(self.personal)]}}))
        self.tick = 0

    def write(self, payload, cwd=None, day='2026-10-19'):
        self.tick += 1
        return append(self.root, payload, str(cwd or self.work), f'{day}T12:00:{self.tick:02d}+08:00')

    def test_regions_boundaries_longest_and_conflict(self):
        self.assertEqual(classify(self.root, str(self.work / 'a')), ['工作'])
        self.assertEqual(classify(self.root, str(self.root / 'bigai-other')), ['未分类'])
        config = {'regions': {'工作': [str(self.work)], '个人': [str(self.work / 'private')]}}
        (self.root / 'config.json').write_text(json.dumps(config))
        self.assertEqual(classify(self.root, str(self.work / 'private' / 'x')), ['个人'])
        config['regions']['冲突'] = [str(self.work / 'private')]
        (self.root / 'config.json').write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            classify(self.root, str(self.work / 'private'))

    def test_switch_resume_multiple_predecessors(self):
        a = self.write(entry())
        b = self.write(entry('switch', [a]), self.personal)
        c = self.write(entry('resume', [a]), self.personal)
        d = self.write(entry('follow_up', [a, b]), self.personal)
        records = {r['path']: r for r in read_all(self.root)}
        self.assertEqual(records[b]['regions'], ['个人'])
        self.assertEqual(records[c]['regions'], ['工作'])
        self.assertEqual(set(records[d]['regions']), {'工作', '个人'})
        self.assertEqual(records[a]['done']['discussion'], 'open')

    def test_patch_chain_backlinks_append_only_and_late_report(self):
        a = self.write(entry())
        original = (self.root / a).read_bytes()
        p = self.write({'kind': 'patch', 'target': a, 'reason': '结论修正', 'changes': {'recap': '已确认分类规则'}}, day='2026-10-20')
        q = self.write({'kind': 'patch', 'target': p, 'reason': '更正起因', 'changes': {'why': '原始需求是可信日报'}}, day='2026-10-21')
        link = self.write({'kind': 'link', 'target': a, 'reason': '补充来源'}, day='2026-10-21')
        self.assertEqual((self.root / a).read_bytes(), original)
        view = inspect(self.root, a)
        self.assertEqual(view['effective']['why'], '原始需求是可信日报')
        self.assertIn(p, view['backlinks'])
        self.assertIn(link, view['backlinks'])
        self.assertIn(q, inspect(self.root, p)['backlinks'])
        records = read_all(self.root)
        snapshot = copy.deepcopy(records)
        report = render(records, date(2026, 10, 19))
        self.assertIn('已确认分类规则', report)
        self.assertIn('原始需求是可信日报', report)
        self.assertIn(q, report)
        self.assertEqual(records, snapshot)
        self.assertEqual(report, render(records, date(2026, 10, 19)))
        self.assertIn('没有符合', render(records, date(2026, 10, 20)))

    def test_no_completion_closed_is_not_resolved(self):
        data = entry()
        data['done']['discussion'] = 'closed'
        self.write(data)
        text = render(read_all(self.root), date(2026, 10, 19), style='journal')
        self.assertIn('解决进度：none；讨论状态：closed', text)
        self.assertIn('实现分类', text)

    def test_legacy_excluded(self):
        old = self.root / 'entries' / '2026-10-19'
        old.mkdir(parents=True)
        (old / 'legacy.md').write_text('schema: 1\n## Done\n- fake completion')
        (old / 'legacy.json').write_text('{"schema": 1}')
        self.assertEqual(read_all(self.root), [])
        self.assertIn('没有符合', render(read_all(self.root), date(2026, 10, 19)))

    def test_reject_invalid_refs_patch_and_collision(self):
        a = self.write(entry())
        for target in ['../../elsewhere.json', 'entries/missing.json']:
            with self.assertRaises(ValueError):
                self.write({'kind': 'patch', 'target': target, 'reason': 'x', 'changes': {'recap': 'x'}})
        with self.assertRaises(ValueError):
            self.write({'kind': 'patch', 'target': a, 'reason': 'x', 'changes': {'timestamp': 'x'}})
        with self.assertRaises(ValueError):
            self.write({'kind': 'patch', 'target': a, 'reason': 'x', 'changes': {'done': {'progress': 'resolved'}}})
        existing_time = read_all(self.root)[0]['timestamp']
        with self.assertRaises(FileExistsError):
            append(self.root, entry(), str(self.work), existing_time)
        with self.assertRaisesRegex(ValueError, 'precede'):
            append(self.root, entry(), str(self.work), '2026-10-18T12:00:00+08:00')

    def test_completion_requires_evidence_and_scope(self):
        data = entry()
        data['done']['progress'] = 'resolved'
        with self.assertRaises(ValueError):
            self.write(data)
        data['done'].update(completed=['配置完成'], evidence=['用户确认'], remaining=[])
        self.write(data)
        self.assertIn('resolved', render(read_all(self.root), date(2026, 10, 19)))

    def test_cli_and_read_only_api(self):
        env = dict(os.environ, MEBREW_HOME=str(self.root))
        result = subprocess.run([sys.executable, '-m', 'mebrew', 'record', '--cwd', str(self.work)], input=json.dumps(entry()), text=True, capture_output=True, env=env, check=True)
        path = result.stdout.strip()
        search = subprocess.run([sys.executable, '-m', 'mebrew', 'search', '--query', '目录', '--region', '工作'], text=True, capture_output=True, env=env, check=True)
        self.assertEqual(json.loads(search.stdout)[0]['path'], path)
        handler = object.__new__(Handler)
        handler.path = '/api/entries'
        responses = []
        handler.send_json = lambda payload, status=200: responses.append((status, payload))
        with patch.dict(os.environ, {'MEBREW_HOME': str(self.root)}):
            handler.do_GET()
        self.assertEqual(responses[0][0], 200)
        self.assertEqual(responses[0][1]['items'][0]['effective']['path'], path)
        self.assertFalse(hasattr(Handler, 'do_POST'))
        self.assertFalse(hasattr(Handler, 'do_DELETE'))
        report = subprocess.run([sys.executable, '-m', 'mebrew', 'report', '--date', date.fromisoformat(read_all(self.root)[0]['timestamp'][:10]).isoformat()], text=True, capture_output=True, env=env, check=True)
        self.assertIn(path, report.stdout)

    def test_reports_api_uses_user_store_and_legacy_is_removed(self):
        reports = self.root / 'reports' / 'daily'
        reports.mkdir(parents=True)
        (reports / '2026-10-20.md').write_text('# 新版报告', encoding='utf-8')
        handler = object.__new__(Handler)
        responses = []
        handler.send_json = lambda payload, status=200: responses.append((status, payload))
        with patch.dict(os.environ, {'MEBREW_HOME': str(self.root)}):
            handler.path = '/api/reports?date=2026-10-20'
            handler.do_GET()
            self.assertEqual(responses[-1], (200, {'items': [{'path': 'reports/daily/2026-10-20.md', 'content': '# 新版报告'}]}))
            handler.path = '/api/legacy'
            handler.do_GET()
            self.assertEqual(responses[-1][0], 404)


if __name__ == '__main__':
    unittest.main()
