# Decision recording

Record meaningful choices and checkpoints in the current entry's `decisions` array, alongside its dialogue and topic links. Continue the topic through the existing search and Where references. Use the unified user store; no separate `.audit` directory or task IDs are needed.

## Capture and reconcile

- Capture a choice when it occurs, including its actual time, declared reason, and available evidence. Include consequential hypotheses, alternatives and tradeoffs when stated, failed attempts, reversals, verification checkpoints, and the actual delivery state. Write at a meaningful checkpoint or with the interaction entry before the final answer; keep intermediate facts across compaction. Record already-made choices without reopening them.
- Distinguish user decisions, agent implementation choices, and pending recommendations in `decision` and `result`. A suggestion awaiting user selection stays pending. An ordinary explanation or trivial edit can have `decisions: []`.
- Put reasons in `rationale` and evidence pointers in `evidence`. For a verification claim, retain the command, working directory, exit status, and relevant observed output in the dialogue or a referenced artifact. Empty output alone does not establish success. Use `evidence: []` and state the gap in `result` when evidence is unavailable; preserve uncertainty rather than inventing proof.
- Before writing, check each decision against this run's accessible dialogue and evidence. Append a correction with the existing patch mechanism if an earlier record is wrong; `changes.decisions` replaces the full array and the original file stays immutable. Completion: choices, failed attempts and outcomes agree with available evidence, and any inaccessible sources are identified.

Recording captures declared reasons and observable facts, not private internal reasoning or every tool event. It introduces no new experiments, reviews, tests, model routing, delegation, commits or publication. This release stores and displays decisions; retrospective scoring and inference of personal thinking patterns require a separate request. Pauses and destination preferences follow the main skill.

## Format

`decisions` is optional for compatibility; absence means an empty list. Each item has:

| Field | Meaning |
| --- | --- |
| `ts` | Actual capture time in ISO 8601 with timezone offset; use the current capture time for supplied past decisions and say when the original time is unknown. |
| `phase` | Useful phase such as investigation, implementation, verification or delivery. |
| `decision` | Concrete choice or checkpoint, identifying who chose when relevant. |
| `rationale` | Stated reason; independent from the topic's Why. State unknown reasons explicitly. |
| `evidence` | List of source pointers: record paths, relevant dialogue excerpts, local artifacts, commits or URLs. Empty when unavailable. |
| `result` | Observed outcome, including pending, failed, reverted, unrun or inconclusive. |

```json
{
  "decisions": [{
    "ts": "2026-12-02T14:00:00+08:00",
    "phase": "implementation",
    "decision": "用户选择将决策记录集成到现有交互记录中，默认开启。",
    "rationale": "让日常协作保留选择依据，当前只要求记录。",
    "evidence": ["当前 entry 的 dialogue.user 原文"],
    "result": "已确认功能方向；实现和验证仍待完成。"
  }]
}
```

Recording semantics adapted from the MIT-licensed pstack-solo `decision-log` skill (0.2.0), particularly its `references/recording.md`. MeBrew uses its own JSON store, topic links, append-only corrections and default activation.
