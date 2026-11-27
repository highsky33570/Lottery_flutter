#!/usr/bin/env python3
"""Minimal REST mock matching docs/API_CONTRACT.md.

Serves Flutter asset fixtures from app/assets/data/.

  python tools/mock_api_server.py
  # listen 0.0.0.0:8787 — LDPlayer reaches host via 10.0.2.2:8787
"""

from __future__ import annotations

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "assets" / "data"


def load(name: str):
    with (DATA / name).open(encoding="utf-8") as f:
        return json.load(f)


class Handler(BaseHTTPRequestHandler):
    server_version = "CnLotteryMock/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[mock-api] {self.address_string()} - {fmt % args}")

    def _send(self, code: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Accept, Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)

        if path == "/api/health":
            self._send(200, {"ok": True, "source": "fixtures"})
            return
        if path == "/api/catalog":
            self._send(200, load("catalog.json"))
            return
        if path == "/api/draws/latest":
            self._send(200, load("latest.json"))
            return
        if path == "/api/home/extras":
            self._send(200, load("home_extras.json"))
            return

        m = re.fullmatch(r"/api/draws/([^/]+)/history", path)
        if m:
            code = m.group(1)
            limit = 60
            if "limit" in qs:
                try:
                    limit = max(1, min(200, int(qs["limit"][0])))
                except ValueError:
                    pass
            bundle = load("history_bundle.json")
            items = (bundle.get("items") or {}).get(code) or []
            self._send(
                200,
                {
                    "source": bundle.get("source", "278250"),
                    "code": code,
                    "items": items[:limit],
                },
            )
            return

        self._send(404, {"error": "not_found", "path": path})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    if not DATA.exists():
        raise SystemExit(f"Missing fixtures dir: {DATA}")
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"CN Lottery mock API on http://{args.host}:{args.port}")
    print("LDPlayer base URL: http://10.0.2.2:8787")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
