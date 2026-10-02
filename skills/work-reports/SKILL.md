---
name: work-reports
description: Generate a daily or weekly work report, diary, or reflection from the interaction records in .agent-reports. Invoke explicitly when a retrospective is wanted.
disable-model-invocation: true
---

# Work reports

Generate the requested period and style from `.agent-reports/entries/` by running:

```bash
python3 .agent-reports/bin/report.py --period daily --style report
```

Choose `daily|weekly` and `report|journal` from the user's request. Use `--date YYYY-MM-DD` when they name an anchor date; daily uses that date and weekly uses its Monday–Sunday week. Add `--output PATH` only when the user requests another destination. The default output is under `.agent-reports/reports/`.

After generation, read the output and report its path plus any material gaps. Preserve the distinction between observed work and reflection:

- `report`: formal, concise, outcome-first; include completed work, rationale/impact, verification, risks or next steps, and applicable domain answers.
- `journal`: first-person reflective; include progress, decisions and motives, friction, learning, and next experiments. Label inference as reflection rather than fact.

Base factual claims only on source records. Consolidate repetitions without dropping distinct work. An empty period produces an explicit no-records result.

