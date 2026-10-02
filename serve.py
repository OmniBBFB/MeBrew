#!/usr/bin/env python3
"""Serve the work report web page and API together."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from api.server import Handler as APIHandler


class Handler(APIHandler, SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api" or path.startswith("/api/"):
            APIHandler.do_GET(self)
        else:
            SimpleHTTPRequestHandler.do_GET(self)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    web = Path(__file__).resolve().parent / "web"
    with ThreadingHTTPServer((args.host, args.port), partial(Handler, directory=str(web))) as server:
        print(f"Work reports: http://{args.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
