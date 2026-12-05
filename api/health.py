"""SlayGuard AI - Vercel Function for the health check.

Native file-based routing serves this file at /api/health. The /health
path is mapped to it by the single plain rewrite in vercel.json
(source /health, destination /api/health); that rewrite only renames
the path, it carries no query parameter and needs no environ parsing.
"""
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silent
        pass

    def _send_json(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if urlparse(self.path).path in ("/api/health", "/health"):
            self._send_json(200, {"ok": True})
        else:
            self._send_json(404, {"error": "not found"})

    def _method_not_allowed(self):
        self._send_json(405, {"error": "method not allowed"})

    do_POST = _method_not_allowed
    do_PUT = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_PATCH = _method_not_allowed
