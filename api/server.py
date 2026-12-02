#!/usr/bin/env python3
"""Read-only HTTP API for agent report files; no third-party packages required."""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mebrew.store import home, inspect, project, read_all


def markdown_files(folder: str) -> list[dict[str, str]]:
    root = home()
    base = root / folder
    if not base.exists():
        return []
    return [
        {"path": str(path.relative_to(root)), "content": path.read_text(encoding="utf-8")}
        for path in sorted(base.rglob("*.md"), reverse=True)
    ]


class Handler(BaseHTTPRequestHandler):
    def send_json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self.send_json({"status": "ok"})
            return
        if parsed.path == "/api/entries":
            try:
                records = read_all(home())
                facts = {r['path']: r for r in project(records)}
                items = []
                for record in reversed(records):
                    view = inspect(home(), record['path'])
                    content = json.dumps(view, ensure_ascii=False, indent=2)
                    items.append({"path": record['path'], "content": content,
                                  "effective": facts.get(record['path']),
                                  "backlinks": view['backlinks']})
                query = parse_qs(parsed.query)
                if "date" in query:
                    items = [item for item in items if query['date'][0] in item['path']]
                self.send_json({"items": items})
            except (ValueError, KeyError, OSError, TypeError) as exc:
                self.send_json({"error": str(exc)}, 500)
            return
        if parsed.path == "/api/reports":
            items = markdown_files("reports")
            query = parse_qs(parsed.query)
            if "date" in query:
                needle = query["date"][0]
                items = [item for item in items if needle in item["path"]]
            self.send_json({"items": items})
            return
        self.send_json({"error": "not found"}, 404)

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"API listening on http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

