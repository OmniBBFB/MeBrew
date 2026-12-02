#!/usr/bin/env python3
"""Install MeBrew skills, archiving old names and previous configuration."""
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-home', type=Path, default=Path.home() / '.codex')
    parser.add_argument('--enable-default', action='store_true', help='enable default MeBrew recording in user AGENTS.md')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    dest = args.codex_home.expanduser().resolve()
    names = ('mebrew', 'brew-reports')
    previous_names = ('bbsd', 'work-reports')
    config = dest / 'config.toml'
    old = config.read_text() if config.exists() else ''
    paths = {dest / 'skills' / name / 'SKILL.md' for name in names + previous_names}
    pattern = r'(?ms)^\[\[skills\.config\]\][^\n]*\n.*?(?=^\[|\Z)'

    def keep(match):
        block = match.group()
        path = re.search(r'^path\s*=\s*[\"\x27](.*?)[\"\x27]\s*$', block, re.M)
        return '' if path and Path(path.group(1)).expanduser().resolve() in paths else block

    new = re.sub(pattern, keep, old).rstrip() + '\n'
    for name in names:
        path = dest / 'skills' / name / 'SKILL.md'
        new += f'\n[[skills.config]]\npath = "{path}"\nenabled = true\n'

    # Prepare every artifact before changing an existing installation.
    agents = dest / 'AGENTS.md'
    text = agents.read_text() if agents.exists() else ''
    active = args.enable_default or '<!-- BBSD_START -->' in text or '<!-- MEBREW_START -->' in text
    with tempfile.TemporaryDirectory(prefix='mebrew-install-') as temporary:
        stage = Path(temporary)
        for name in names:
            shutil.copytree(repo / 'skills' / name, stage / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copytree(repo / 'mebrew', stage / 'mebrew' / 'scripts' / 'mebrew', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        archive = dest / 'skill-backups' / f"mebrew-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
        archive.mkdir(parents=True)
        if config.exists():
            shutil.copy2(config, archive / 'config.toml')
        if active and agents.exists():
            shutil.copy2(agents, archive / 'AGENTS.md')
        (dest / 'skills').mkdir(exist_ok=True)
        for name in names + previous_names:
            target = dest / 'skills' / name
            if target.exists() or target.is_symlink():
                shutil.move(str(target), str(archive / name))
        for name in names:
            shutil.copytree(stage / name, dest / 'skills' / name)
        config.write_text(new)
        if active:
            block = ('<!-- MEBREW_START -->\n## MeBrew\n\n'
                     'For substantive interactions, use the installed `mebrew` skill at '
                     f'`{dest / "skills" / "mebrew" / "SKILL.md"}` before the final answer. '
                     'Respect an explicit user pause. The skill defines recording semantics '
                     'and completion criteria; no reply footer is required.\n<!-- MEBREW_END -->')
            text = re.sub(r'(?s)<!-- BBSD_START -->.*?<!-- BBSD_END -->', '', text)
            text = re.sub(r'(?s)<!-- MEBREW_START -->.*?<!-- MEBREW_END -->', '', text)
            text = re.sub(r'(?s)<!-- WORK_REPORTS_START -->.*?<!-- WORK_REPORTS_END -->', '', text)
            agents.write_text(text.rstrip() + '\n\n' + block + '\n')
    print(f'Installed: {dest / "skills" / "mebrew"}')
    print(f'Installed: {dest / "skills" / "brew-reports"}')
    print(f'Previous versions/configuration archived: {archive}')
    print('MeBrew default recording enabled.' if active else 'Skills updated; user AGENTS.md activation unchanged.')


if __name__ == '__main__':
    main()
