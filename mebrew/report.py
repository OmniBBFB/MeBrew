"""Deterministic reports over corrected facts."""
import json
from datetime import date, datetime, timedelta

from .store import project


def render(records: list[dict], day: date, period: str = 'daily', style: str = 'report', region: str | None = None) -> str:
    if period not in {'daily', 'weekly'} or style not in {'report', 'journal'}:
        raise ValueError('invalid report period or style')
    start = day if period == 'daily' else day - timedelta(days=day.weekday())
    end = start if period == 'daily' else start + timedelta(days=6)
    facts = [r for r in project(records) if start <= datetime.fromisoformat(r['timestamp']).date() <= end and (region is None or region in r['regions'])]
    name = ('日报' if period == 'daily' else '周报') if style == 'report' else ('日记' if period == 'daily' else '周记')
    lines = [f'# {name}：{start} — {end}', '', '口径：采用全部已知修正后的事实；历史 schema 1 不参与。', '']
    if not facts:
        lines.append('本期没有符合条件的新记录。')
    for r in facts:
        done = r['done']
        lines += [f"## {r['recap']}", '', f"来源：{r['path']}", f"区域：{', '.join(r['regions'])}", f"起因与目标：{r['why']}", f"局部路径（{r['where']['relation']}）：{r['where']['explanation']}", f"前序：{', '.join(r['where']['previous']) or '无'}", f"解决进度：{done['progress']}；讨论状态：{done['discussion']}"]
        for label, key in [('已解决范围', 'completed'), ('证据', 'evidence'), ('剩余事项', 'remaining')]:
            lines.append(f"{label}：{'；'.join(done[key]) or '无新增记录'}")
        for decision in r['decisions']:
            lines += [f"决策（{decision['ts']}，{decision['phase']}）：{decision['decision']}",
                      f"决策理由：{decision['rationale']}",
                      f"决策证据：{'；'.join(decision['evidence']) or '未提供可核查证据'}",
                      f"观察结果：{decision['result']}"]
        if r['corrections']:
            lines.append(f"修正来源：{', '.join(r['corrections'])}")
        if r['backlinks']:
            lines.append(f"后续引用：{', '.join(r['backlinks'])}")
        if style == 'journal':
            lines.append('回顾依据：本条记录的起因、局部推进与解决事实；未推断个人感受。')
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'
