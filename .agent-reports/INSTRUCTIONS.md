# Interaction recording

Record one file per substantive response with:

```bash
python3 .agent-reports/bin/record.py \
  --summary "the direct answer or outcome" \
  --done "specific completed action or finding" \
  --why "the actual reason, constraint, or evidence behind that action"
```

Repeat `--done` and `--why` as needed. Add applicable domain answers with `--answer "Question=Answer"`. The command writes to `.agent-reports/entries/YYYY-MM-DD/`; treat its printed path as the completion criterion. Record only work actually completed in the current interaction, with concrete file names, decisions, and verification results where useful. Keep `summary` and `done` concise. Make `why` detailed enough to reconstruct the decision without inventing motives.

For conversational acknowledgements, clarification-only replies, or replies where no useful work occurred, skip the file.

End the user-facing reply with exactly this compact shape, derived from the same facts:

```text
Recap: <answer/outcome>
Done: <specific work, comma-separated>
Why: <brief decision reason>
```

Keep the recap to three lines. Do not mention internal logging mechanics unless they affect the user.

