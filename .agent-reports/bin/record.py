#!/usr/bin/env python3
"""Write one auditable interaction record to the fixed dot directory."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import re
import uuid


ROOT = Path(__file__).resolve().parents[1]


def clean(value: str) -> str:
    return " ".join(value.strip().split())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", required=True)
    parser.add_argument("--done", action="append", required=True)
    parser.add_argument("--why", action="append", required=True)
    parser.add_argument("--answer", action="append", default=[])
    parser.add_argument("--at", help="ISO-8601 timestamp, primarily for import/testing")
    args = parser.parse_args()

    when = datetime.fromisoformat(args.at) if args.at else datetime.now().astimezone()
    target = ROOT / "entries" / when.date().isoformat()
    target.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", clean(args.summary).lower()).strip("-")[:36]
    slug = slug or "interaction"
    path = target / f"{when.strftime('%H%M%S')}-{slug}-{uuid.uuid4().hex[:6]}.md"

    answers: list[tuple[str, str]] = []
    for raw in args.answer:
        if "=" not in raw:
            parser.error("--answer must use Question=Answer")
        question, answer = raw.split("=", 1)
        answers.append((clean(question), clean(answer)))

    lines = [
        "---",
        f'timestamp: "{when.isoformat()}"',
        "schema: 1",
        "---",
        "",
        "## Summary",
        "",
        clean(args.summary),
        "",
        "## Done",
        "",
        *[f"- {clean(item)}" for item in args.done],
        "",
        "## Why",
        "",
        *[f"- {clean(item)}" for item in args.why],
    ]
    if answers:
        lines.extend(["", "## Domain answers", ""])
        lines.extend(f"- **{q}** {a}" for q, a in answers)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(path.relative_to(ROOT.parent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
