---
name: brew-reports
description: Generate a daily or weekly report or journal from the unified MeBrew records.
---

# Brew reports

Resolve `<skill-directory>` to the directory containing this SKILL.md. Run the sibling MeBrew skill runner from any working directory:

```bash
python3 <skill-directory>/../mebrew/scripts/run.py report --period daily --style report
```

Use daily/weekly, report/journal, --date YYYY-MM-DD, and optional --region according to the request. Only use --output for a requested saved artifact. The runner selects the same user store as the sibling [MeBrew skill](../mebrew/SKILL.md), including legacy directory compatibility; legacy schema 1 history is excluded. All known corrections apply to the original period. Read the output, retain source paths and factual gaps, and avoid inventing feelings or completed work. This skill only generates reports; it does not enable recording.
