# Recording format

Entry example (all shown fields required; optional `decisions` is described in [decision-recording.md](decision-recording.md)):

```json
{
  "kind": "entry",
  "recap": "本次确认了区域匹配规则。",
  "why": "为生成可信工作与个人回顾，需要保留议题产生的场景；原始目标是区分工作和个人记录，当前目标不变。",
  "where": {
    "relation": "new",
    "explanation": "用户提出按起始目录分类，本轮明确最长目录匹配。",
    "previous": []
  },
  "done": {
    "progress": "partial",
    "discussion": "open",
    "completed": ["区域规则已确认"],
    "evidence": ["用户明确同意该规则的原文或来源"],
    "remaining": ["实现区域匹配"]
  },
  "dialogue": [
    {"role": "user", "text": "必要的原始问题摘录", "source": "当前会话，摘录"},
    {"role": "assistant", "text": "必要的原始回答摘录", "source": "当前会话，摘录"}
  ]
}
```

`previous` contains existing `entries/YYYY-MM-DD/HHMMSS-microseconds.json` paths; no stable topic IDs. An entry may cover several related topics; list relevant predecessors and clearly distinguish each goal's progress in the text. Prefer separate entries when topics have unrelated origins or different Done states.

A correction replaces supplied fields wholesale, retaining the original record's timestamp, directory and regions:

`changes.decisions` replaces the full decision array. Omitted `decisions` in existing records is treated as `[]`; no historical backfill is performed.

```json
{"kind":"patch","target":"entries/2026-10-19/120000-000000.json","reason":"此前误判完成，验收仍未通过","changes":{"done":{"progress":"partial","discussion":"open","completed":["实现已提交"],"evidence":["实际提交路径或哈希"],"remaining":["验收"]}}}
```

An annotation adds a link without overriding facts:

```json
{"kind":"link","target":"entries/2026-10-19/120000-000000.json","reason":"补充说明或相关来源"}
```

Region configuration is user-maintained `config.json` in the selected user store (see the main skill for new and legacy directory selection):

```json
{"regions":{"工作":["~/bigai"],"个人":["~/app"]}}
```

No configuration means 未分类. Paths use real directory ancestry, longest match wins, equal-depth conflicting labels fail. Follow-ups, continuations, resumptions and goal changes inherit the linked original regions; new/switch records use the actual starting directory. Multiple predecessors can inherit several labels. This configuration changes future classifications only.
