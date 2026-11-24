"""Serve a local, deterministic simulation. No bank, LLM, or external service."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import webbrowser

try:
    from .simulation import SCENARIOS, simulate
except ImportError:  # Direct script invocation from the quick start.
    from simulation import SCENARIOS, simulate

ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8")}


class DemoHandler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path in ASSETS:
            filename, content_type = ASSETS[parsed.path]
            self._send(Path(__file__).with_name(filename).read_bytes(), content_type)
        elif parsed.path == "/api/cases":
            self._send(json.dumps([asdict(case) for case in SCENARIOS]).encode(), "application/json")
        elif parsed.path == "/api/run":
            case_id = parse_qs(parsed.query).get("case", [""])[0]
            try:
                payload = simulate(case_id)
            except ValueError:
                self._send(b'{"error":"unknown case"}', "application/json", HTTPStatus.BAD_REQUEST)
                return
            self._send(json.dumps(payload).encode(), "application/json")
        else:
            self._send(b"not found", "text/plain", HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: object) -> None:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    # Deliberately loopback-only: this development server is not public hosting.
    server = ThreadingHTTPServer(("127.0.0.1", args.port), DemoHandler)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Guardian synthetic demo: {url}", flush=True)
    print("No real money or external services. Press Ctrl+C to stop.", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping demo.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
