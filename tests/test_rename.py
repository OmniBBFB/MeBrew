"""Naming migration preserves history selection and unrelated skills."""
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mebrew.store import home


class RenameTests(unittest.TestCase):
    def test_store_selection_and_legacy_override(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)

            def expand(path):
                text = str(path)
                return root / text[2:] if text.startswith('~/') else path

            with patch.dict(os.environ, {}, clear=True), patch('mebrew.store.Path.expanduser', autospec=True, side_effect=expand):
                self.assertEqual(home(), root / '.mebrew')
                (root / '.bbsd').mkdir()
                self.assertEqual(home(), root / '.bbsd')
                (root / '.mebrew').mkdir()
                self.assertEqual(home(), root / '.mebrew')
                with patch.dict(os.environ, {'BBSD_HOME': str(root / 'old-override')}):
                    self.assertEqual(home(), root / 'old-override')
                    with patch.dict(os.environ, {'MEBREW_HOME': str(root / 'new-override')}):
                        self.assertEqual(home(), root / 'new-override')

    def test_installer_renames_enabled_skills_and_preserves_decision_log(self):
        repo = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as temporary:
            dest = Path(temporary) / 'codex'
            for name in ('bbsd', 'work-reports', 'decision-log'):
                folder = dest / 'skills' / name
                folder.mkdir(parents=True)
                (folder / 'SKILL.md').write_text(f'original {name}')
            decision_path = dest / 'skills/decision-log/SKILL.md'
            decision_bytes = decision_path.read_bytes()
            old = 'model = "example"\n'
            for name in ('bbsd', 'work-reports', 'decision-log'):
                old += f'\n[[skills.config]]\npath = "{dest / "skills" / name / "SKILL.md"}"\nenabled = false\n'
            (dest / 'config.toml').write_text(old)
            (dest / 'AGENTS.md').write_text('Keep this rule.\n<!-- BBSD_START -->\nold enabled rule\n<!-- BBSD_END -->\n')
            command = [sys.executable, str(repo / 'scripts/install-skills.py'), '--codex-home', str(dest)]
            subprocess.run(command, check=True, capture_output=True)
            self.assertFalse((dest / 'skills/bbsd').exists())
            self.assertFalse((dest / 'skills/work-reports').exists())
            self.assertEqual(decision_path.read_bytes(), decision_bytes)
            config = (dest / 'config.toml').read_text()
            rows = re.findall(r'\[\[skills\.config\]\]\npath = "([^"]+)"\nenabled = (true|false)', config)
            settings = {Path(path).parent.name: enabled == 'true' for path, enabled in rows}
            self.assertEqual(settings, {'decision-log': False, 'mebrew': True, 'brew-reports': True})
            self.assertIn('model = "example"', config)
            agents = (dest / 'AGENTS.md').read_text()
            self.assertIn('Keep this rule.', agents)
            self.assertNotIn('BBSD_START', agents)
            self.assertIn(str(dest / 'skills/mebrew/SKILL.md'), agents)
            backups = list((dest / 'skill-backups').iterdir())
            self.assertEqual((backups[0] / 'config.toml').read_text(), old)
            self.assertEqual((backups[0] / 'bbsd/SKILL.md').read_text(), 'original bbsd')
            subprocess.run(command, check=True, capture_output=True)
            repeated = (dest / 'config.toml').read_text()
            self.assertEqual(repeated, config)
            self.assertEqual((dest / 'AGENTS.md').read_text().count('<!-- MEBREW_START -->'), 1)
            runner = dest / 'skills/mebrew/scripts/run.py'
            self.assertTrue((runner.parent / 'mebrew/__main__.py').exists())
            self.assertFalse((runner.parent / 'bbsd').exists())
            env = dict(os.environ, MEBREW_HOME=str(dest / 'isolated-store'))
            report = subprocess.run([sys.executable, str(runner), 'report', '--date', '2026-12-02'],
                                    cwd=temporary, env=env, capture_output=True, text=True, check=True)
            self.assertIn('没有符合条件', report.stdout)

    def test_plain_install_does_not_activate_recording(self):
        repo = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as temporary:
            dest = Path(temporary) / 'codex'
            subprocess.run([sys.executable, str(repo / 'scripts/install-skills.py'), '--codex-home', str(dest)],
                           check=True, capture_output=True)
            self.assertFalse((dest / 'AGENTS.md').exists())


if __name__ == '__main__':
    unittest.main()
