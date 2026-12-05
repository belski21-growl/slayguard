"""SlayGuard AI - Vercel Function for POST /api/audit.

Native file-based routing (no rewrites): Vercel serves this file at its
file path, so POST /api/audit reaches this handler directly. The handler
is a BaseHTTPRequestHandler subclass named `handler`, one of the top-level
names the Python runtime loads from a file under api/.

Calls the existing analyze() + explain() unchanged; the JSON response is
byte-for-byte the same shape as the local server (app.py), including big
ints in meta sent as strings and explanation + explanation_mode.
Only POST is allowed; anything else gets 405.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analyzer import analyze  # noqa: E402
from llm import explain  # noqa: E402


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

    def _method_not_allowed(self):
        self._send_json(405, {"error": "method not allowed"})

    def do_POST(self):
        from urllib.parse import urlparse

        if urlparse(self.path).path != "/api/audit":
            self._send_json(404, {"error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        try:
            payload = json.loads(self.rfile.read(n) or b"{}")
            address = (payload.get("address") or "").strip()
            chain = (payload.get("chain") or "bsc").strip().lower()
            result = analyze(address, chain)
            text, mode = explain(result)
            result["explanation"] = text
            result["explanation_mode"] = mode
            # JS numbers lose precision above 2**53; send huge ints as
            # strings so the UI shows the exact supply (same as app.py).
            for k, v in (result.get("meta") or {}).items():
                if isinstance(v, int) and abs(v) > 2 ** 53:
                    result["meta"][k] = str(v)
            self._send_json(200, result)
        except ValueError as e:
            self._send_json(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            self._send_json(500, {"error": f"audit failed: {type(e).__name__}: {e}"})

    do_GET = _method_not_allowed
    do_PUT = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_PATCH = _method_not_allowed
