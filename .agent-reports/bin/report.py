#!/usr/bin/env python3
"""Aggregate interaction Markdown files into daily/weekly reports."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Entry:
    timestamp: str = ""
    summary: str = ""
    done: list[str] = field(default_factory=list)
    why: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=list)


def parse_entry(path: Path) -> Entry:
    entry = Entry()
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("timestamp:"):
            entry.timestamp = line.split(":", 1)[1].strip().strip('"')
        elif line.startswith("## "):
            section = line[3:].lower()
        elif line.startswith("- "):
            value = line[2:].strip()
            if section == "done":
                entry.done.append(value)
            elif section == "why":
                entry.why.append(value)
            elif section == "domain answers":
                entry.answers.append(value)
        elif section == "summary" and line.strip():
            entry.summary = line.strip()
    return entry


def unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(item for item in items if item))


def render(entries: list[Entry], start: date, end: date, style: str) -> str:
    title_kind = "Work Report" if style == "report" else "Work Journal"
    period = str(start) if start == end else f"{start} to {end}"
    title = f"# {title_kind}: {period}"
    if not entries:
        return f"{title}\n\nNo interaction records were found for this period.\n"

    summaries = unique([e.summary for e in entries])
    done = unique([v for e in entries for v in e.done])
    why = unique([v for e in entries for v in e.why])
    answers = unique([v for e in entries for v in e.answers])
    if style == "report":
        sections = [
            ("Outcomes", summaries),
            ("Completed work", done),
            ("Rationale and impact", why),
            ("Domain notes", answers),
        ]
    else:
        sections = [
            ("What moved forward", summaries + done),
            ("Why I chose this path", why),
            ("Questions I can now answer", answers),
            ("Reflection", ["Review these decisions for reusable lessons, friction, and the next smallest experiment."]),
        ]
    lines = [title, "", f"Records: {len(entries)}", ""]
    for heading, values in sections:
        if values:
            lines.extend([f"## {heading}", "", *[f"- {v}" for v in values], ""])
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--period", choices=("daily", "weekly"), required=True)
    parser.add_argument("--style", choices=("report", "journal"), required=True)
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    start = args.date if args.period == "daily" else args.date - timedelta(days=args.date.weekday())
    end = start if args.period == "daily" else start + timedelta(days=6)
    paths: list[Path] = []
    cursor = start
    while cursor <= end:
        paths.extend(sorted((ROOT / "entries" / cursor.isoformat()).glob("*.md")))
        cursor += timedelta(days=1)
    entries = sorted((parse_entry(p) for p in paths), key=lambda e: e.timestamp)
    output = args.output or ROOT / "reports" / args.period / f"{start}-{args.style}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(entries, start, end, args.style), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
