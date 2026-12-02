"""User store, validation, and effective record projection."""
from __future__ import annotations

import copy
import json
import os
from datetime import datetime
from pathlib import Path

RELATIONS = {'new', 'follow_up', 'continue', 'switch', 'resume', 'goal_change'}
EDITABLE = {'recap', 'why', 'where', 'done', 'dialogue', 'decisions'}


def home() -> Path:
    configured = os.environ.get('MEBREW_HOME') or os.environ.get('BBSD_HOME')
    if configured:
        return Path(configured).expanduser().resolve()
    current = Path('~/.mebrew').expanduser()
    legacy = Path('~/.bbsd').expanduser()
    # Keep existing history in use without moving or rewriting records.
    return (legacy if not current.exists() and legacy.exists() else current).resolve()


def read_all(root: Path) -> list[dict]:
    result = []
    for path in sorted((root / 'entries').glob('*/*.json')):
        record = json.loads(path.read_text())
        if record.get('schema') == 2:
            result.append(dict(record, path=path.relative_to(root).as_posix()))
    return sorted(result, key=lambda r: (datetime.fromisoformat(r['timestamp']), r['path']))


def reference(root: Path, value: str, records: dict) -> str:
    if not isinstance(value, str):
        raise ValueError('reference must be a relative record path')
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()) or value not in records:
        raise ValueError(f'unknown or invalid record reference: {value}')
    return value


def validate(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError('record must be an object')
    for field in ('recap', 'why'):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise ValueError(f'{field} must be a nonempty string')
    where, done = data.get('where'), data.get('done')
    if not isinstance(where, dict) or where.get('relation') not in RELATIONS:
        raise ValueError('where.relation is invalid')
    if not isinstance(where.get('explanation'), str) or not where['explanation'].strip():
        raise ValueError('where.explanation is required')
    if not isinstance(where.get('previous'), list) or not all(isinstance(p, str) for p in where['previous']):
        raise ValueError('where.previous must be a list of paths')
    if not isinstance(done, dict) or done.get('progress') not in {'none', 'partial', 'resolved'}:
        raise ValueError('done.progress is invalid')
    if done.get('discussion') not in {'open', 'paused', 'closed', 'abandoned'}:
        raise ValueError('done.discussion is invalid')
    for field in ('completed', 'evidence', 'remaining'):
        if not isinstance(done.get(field), list) or not all(isinstance(v, str) for v in done[field]):
            raise ValueError(f'done.{field} must be a string list')
    if done['progress'] != 'none' and (not done['completed'] or not done['evidence']):
        raise ValueError('partial/resolved progress requires completed scope and evidence')
    if done['progress'] == 'partial' and not done['remaining']:
        raise ValueError('partial progress requires remaining scope')
    if done['progress'] == 'resolved' and done['remaining']:
        raise ValueError('resolved scope cannot have remaining work')
    dialogue = data.get('dialogue')
    if not isinstance(dialogue, list) or not dialogue:
        raise ValueError('dialogue must contain necessary original question/answer excerpts')
    for turn in dialogue:
        if not isinstance(turn, dict) or turn.get('role') not in {'user', 'assistant'} or not isinstance(turn.get('text'), str) or not turn['text'].strip():
            raise ValueError('dialogue requires user/assistant role and nonempty text')
    if {turn['role'] for turn in dialogue} != {'user', 'assistant'}:
        raise ValueError('dialogue requires both original question and answer excerpts')
    decisions = data.get('decisions', [])
    if not isinstance(decisions, list):
        raise ValueError('decisions must be a list')
    for decision in decisions:
        if not isinstance(decision, dict):
            raise ValueError('each decision must be an object')
        for field in ('ts', 'phase', 'decision', 'rationale', 'result'):
            if not isinstance(decision.get(field), str) or not decision[field].strip():
                raise ValueError(f'decision.{field} must be a nonempty string')
        try:
            timestamp = datetime.fromisoformat(decision['ts'])
        except ValueError as exc:
            raise ValueError('decision.ts must be an ISO timestamp') from exc
        if timestamp.tzinfo is None:
            raise ValueError('decision.ts requires timezone offset')
        if not isinstance(decision.get('evidence'), list) or not all(isinstance(v, str) and v.strip() for v in decision['evidence']):
            raise ValueError('decision.evidence must be a list of nonempty strings')


def classify(root: Path, cwd: str) -> list[str]:
    config = root / 'config.json'
    regions = json.loads(config.read_text()).get('regions', {}) if config.exists() else {}
    matches = []
    for label, folders in regions.items():
        if not isinstance(folders, list) or not all(isinstance(f, str) for f in folders):
            raise ValueError('region directories must be string lists')
        for folder in folders:
            base = Path(folder).expanduser().resolve()
            if Path(cwd).resolve().is_relative_to(base):
                matches.append((len(base.parts), label))
    if not matches:
        return ['未分类']
    depth = max(d for d, _ in matches)
    labels = sorted({label for d, label in matches if d == depth})
    if len(labels) > 1:
        raise ValueError('ambiguous region configuration')
    return labels


def project(records: list[dict]) -> list[dict]:
    """Apply corrections without mutating records; retain computed backlinks."""
    records = sorted(records, key=lambda r: (datetime.fromisoformat(r['timestamp']), r['path']))
    by_path, targets, backlinks = {}, {}, {r['path']: [] for r in records}
    for raw in records:
        r = copy.deepcopy(raw)
        path = r['path']
        if r['kind'] == 'entry':
            r.setdefault('decisions', [])
            r['corrections'] = []
            by_path[path] = r
            refs = r['where']['previous']
        else:
            target = r['target']
            if target not in targets and target not in by_path:
                raise ValueError(f'forward or missing correction/link target: {target}')
            refs = [target]
            if r['kind'] == 'patch':
                original = targets.get(target, target)
                if original not in by_path:
                    raise ValueError('patch target must be entry or patch')
                targets[path] = original
                by_path[original].update(copy.deepcopy(r['changes']))
                validate(by_path[original])
                by_path[original]['corrections'].append(path)
                refs += r['changes'].get('where', {}).get('previous', [])
        for target in refs:
            if target not in backlinks:
                raise ValueError(f'missing reference: {target}')
            if path not in backlinks[target]:
                backlinks[target].append(path)
    for path, r in by_path.items():
        r['backlinks'] = backlinks[path]
    return list(by_path.values())


def append(root: Path, payload: dict, cwd: str, at: str | None = None) -> str:
    records = read_all(root)
    by_path = {r['path']: r for r in records}
    when = datetime.fromisoformat(at) if at else datetime.now().astimezone()
    if when.tzinfo is None:
        raise ValueError('timestamp requires timezone offset')
    if records and when < datetime.fromisoformat(records[-1]['timestamp']):
        raise ValueError('append timestamp cannot precede existing history')
    kind = payload.get('kind', 'entry')
    r = {'schema': 2, 'kind': kind, 'timestamp': when.isoformat()}
    if kind == 'entry':
        validate(payload)
        r.update({k: copy.deepcopy(payload[k]) for k in EDITABLE if k in payload})
        r.setdefault('decisions', [])
        for ref in r['where']['previous']:
            reference(root, ref, by_path)
            if by_path[ref]['kind'] != 'entry':
                raise ValueError('previous must reference an entry')
        r['cwd'] = str(Path(cwd).expanduser().resolve())
        r['regions'] = classify(root, r['cwd'])
        if r['where']['previous'] and r['where']['relation'] not in {'new', 'switch'}:
            r['regions'] = sorted({label for p in r['where']['previous'] for label in by_path[p]['regions']})
    elif kind in {'patch', 'link'}:
        r['target'] = reference(root, payload['target'], by_path)
        r['reason'] = payload.get('reason', '')
        if not isinstance(r['reason'], str) or not r['reason'].strip():
            raise ValueError('patch/link reason is required')
        if kind == 'patch':
            changes = payload.get('changes')
            if not isinstance(changes, dict) or not changes or changes.keys() - EDITABLE:
                raise ValueError('patch changes must contain editable fields only')
            r['changes'] = copy.deepcopy(changes)
            for ref in changes.get('where', {}).get('previous', []):
                reference(root, ref, by_path)
                if by_path[ref]['kind'] != 'entry':
                    raise ValueError('previous must reference an entry')
    else:
        raise ValueError('kind must be entry, patch or link')
    rel = f"entries/{when.date()}/{when.strftime('%H%M%S-%f')}.json"
    project(records + [dict(r, path=rel)])
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(r, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return rel


def inspect(root: Path, path: str) -> dict:
    records = read_all(root)
    reference(root, path, {r['path']: r for r in records})
    effective = {r['path']: r for r in project(records)}
    raw = next(r for r in records if r['path'] == path)
    backlinks = [r['path'] for r in records if r.get('target') == path or path in r.get('where', {}).get('previous', []) or path in r.get('changes', {}).get('where', {}).get('previous', [])]
    return {'raw': raw, 'effective': effective.get(path), 'backlinks': backlinks}
