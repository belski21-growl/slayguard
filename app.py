"""SlayGuard AI — stdlib HTTP server. Run: python3 app.py (port 8765)."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from analyzer import analyze
from llm import explain

ROOT = Path(__file__).parent
STATIC = ROOT / "static"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # senyap
        pass

    def _send(self, code, body, ctype="application/json"):
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, (STATIC / "index.html").read_bytes(), "text/html")
        elif path == "/health":
            self._send(200, json.dumps({"ok": True}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/audit":
            self._send(404, json.dumps({"error": "not found"}))
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(n) or b"{}")
            address = (payload.get("address") or "").strip()
            chain = (payload.get("chain") or "bsc").strip().lower()
            result = analyze(address, chain)
            text, mode = explain(result)
            result["explanation"] = text
            result["explanation_mode"] = mode
            # JS numbers lose precision above 2**53; send huge ints as strings
            # so the UI shows the exact supply instead of scientific notation.
            for k, v in (result.get("meta") or {}).items():
                if isinstance(v, int) and abs(v) > 2 ** 53:
                    result["meta"][k] = str(v)
            self._send(200, json.dumps(result))
        except ValueError as e:
            self._send(400, json.dumps({"error": str(e)}))
        except Exception as e:  # noqa: BLE001
            self._send(500, json.dumps({"error": f"audit failed: {type(e).__name__}: {e}"}))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"SlayGuard AI running at http://0.0.0.0:{port}")
    srv.serve_forever()
