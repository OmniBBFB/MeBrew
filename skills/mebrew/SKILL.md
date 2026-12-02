---
name: mebrew
description: Record substantive interactions and meaningful decisions by default in MeBrew, resume prior topics, close discussions, and correct records in the unified user store. Skip recording when the user pauses it.
---

# MeBrew

Record substantive interactions by default before the final answer. Skip acknowledgements, clarification-only replies with no useful findings, and interactions the user asks not to record. An explicit pause persists until the user resumes recording. Record only the current interaction; do not backfill unrecorded history unless requested. No mandatory reply footer. Resolve `<skill-directory>` to the directory containing this SKILL.md. The bundled runner works from any working directory; keep the user's actual interaction directory for --cwd. Storage uses MEBREW_HOME, then the compatible BBSD_HOME override. Otherwise use `~/.mebrew/`, falling back to existing `~/.bbsd/` when the new directory does not exist. Keep all history in the selected store; no migration is needed.

## Resume and record

Meaningful decision recording is enabled by default with interaction recording. Read [decision-recording.md](decision-recording.md) when implementation, experiments, or consequential choices arise. A pause of all recording covers decisions too; a decision-only pause leaves interaction recording active and persists until explicitly resumed. This mode only records declared choices and existing evidence; retain the user's requested workflow and endpoint.

1. Search history with `python3 <skill-directory>/scripts/run.py search --query 'relevant terms'`. Search several short queries when needed; an empty query lists all candidates. Read relevant records with `python3 <skill-directory>/scripts/run.py inspect <path>`. Completion: identify the most plausible prior exchanges, or state that no reliable association is available. The LLM judges continuity; the program does not assign topic IDs. Closed topics can still be resumed.
2. Prepare JSON using [record-format.md](record-format.md). Recap answers what this response said. Why explains the large problem's origin and original/current goals. Where explains why this local question arose from the preceding question and answer; select new/follow_up/continue/switch/resume/goal_change and relevant prior entry paths. Preserve the original origin when goals change. If association is uncertain, explain uncertainty and leave previous empty rather than fabricate a link.
3. Record Done only for evidenced resolved scope, with remaining work; keep discussion state independent. To explicitly end a discussion, append an entry describing closed/paused/abandoned and its actual resolution progress. commit/push proves only the evidenced stage. Preserve necessary original user/assistant excerpts, label omissions and excerpt sources, and avoid copying unrelated credentials or private content.
4. Write JSON to a temporary input file, then run `python3 <skill-directory>/scripts/run.py record --input <file> --cwd <actual interaction directory>`. The directory is the user's interaction location, not the tool's repository working directory. Completion: inspect the returned path and verify content and inferred regions. Report a write failure truthfully. Installation and activation are separate user-authorized operations.

## Correct and link

Append a patch or link using the same recording command. Read the target first. A patch contains complete replacements for the fields it changes, plus the correction reason. A patch may target an earlier patch; the original remains immutable. Inspect computes backlinks; never edit old files to insert links. Corrections affect reports of the original period. Schema 1 history is archival only and cannot be referenced as current evidence.

## Reports

Use `python3 <skill-directory>/scripts/run.py report --period daily|weekly --style report|journal --date YYYY-MM-DD`, optionally `--region 工作` and `--output <requested path>`. Reports apply all corrections before filtering dates. Report facts and sources without inferring feelings or long-term thinking patterns; knowledge-base generation is outside this release.
