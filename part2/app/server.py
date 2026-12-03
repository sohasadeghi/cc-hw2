"""HTTP API for the lab queue.

Bodies are plain text, not JSON:
  GET  /health                  200  ok
  POST /join   {"name": "..."}  200  ticket number, or 400 if the name is rejected
  POST /next                    200  name, or 404 empty

Listen on PORT (default 8000). The queue file is DATA_DIR/queue.txt
(DATA_DIR defaults to /data). main() must bind 0.0.0.0 so the published
port is reachable. serve() must use the host it is given.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


def serve(host: str, port: int, data_dir: str) -> None:
    """Listen until the process is stopped. Use join and take from app.queue."""
    queue_path = Path(data_dir) / "queue.txt"
    Path(data_dir).mkdir(parents=True, exist_ok=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A003
            # Keep default access logs for proxy demos.
            super().log_message(format, *args)

        def _send(self, status: int, body: str) -> None:
            payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send(200, "ok")
                return
            self._send(404, "not found")

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/join":
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length else b""
                try:
                    payload = json.loads(raw.decode("utf-8"))
                    if not isinstance(payload, dict) or "name" not in payload:
                        raise ValueError("missing name")
                    name = payload["name"]
                    if not isinstance(name, str):
                        raise ValueError("name must be a string")
                    ticket = join(queue_path, name)
                except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
                    self._send(400, "bad request")
                    return
                self._send(200, str(ticket))
                return

            if self.path == "/next":
                try:
                    name = take(queue_path)
                except LookupError:
                    self._send(404, "empty")
                    return
                self._send(200, name)
                return

            self._send(404, "not found")

    server = ThreadingHTTPServer((host, port), Handler)
    server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
