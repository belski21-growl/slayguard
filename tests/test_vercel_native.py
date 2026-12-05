"""Local verification of the native Vercel routing (no rewrites, no __path).

Calls each handler exactly the way Vercel does: the BaseHTTPRequestHandler
subclass named `handler` in api/audit.py and api/health.py, served over
real HTTP on 127.0.0.1. The homepage is a static file under public/, so
it is checked from disk (byte count + md5), the way Vercel serves it.
Also checks the local server (app.py) serves / and /health from public/.

Expects: / -> 18906-byte R2 UI; /api/health -> 200 {"ok": true};
GET /api/audit -> 405; POST /api/audit WBNB -> GO 100;
POST /api/audit USDC -> CAUTION 75 with the upgrade-proxy finding.
No key in env, so explanation_mode is heuristic.
"""
import hashlib
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from api.audit import handler as audit_handler  # noqa: E402
from api.health import handler as health_handler  # noqa: E402
from app import Handler as local_handler  # noqa: E402

AUDIT_PORT = 8792
HEALTH_PORT = 8793
LOCAL_PORT = 8794

WBNB = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

fails = []


def check(label, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {label} {detail}")
    if not ok:
        fails.append(label)


def serve(handler_cls, port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler_cls)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


audit_srv = serve(audit_handler, AUDIT_PORT)
health_srv = serve(health_handler, HEALTH_PORT)
local_srv = serve(local_handler, LOCAL_PORT)


def get(port, path):
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{port}{path}", timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def post(port, path, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read()), time.monotonic() - t0
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), time.monotonic() - t0


# 1. Static homepage: byte-identical R2 UI, served from public/ by Vercel.
html = (ROOT / "public" / "index.html").read_bytes()
check("public/index.html 18906 byte",
      len(html) == 18906, f"({len(html)} byte)")
check("public/index.html md5 R2",
      hashlib.md5(html).hexdigest() == "e2e674bcee64c8aff129489a0a963f73")
check("public/index.html berisi SlayGuard", b"SlayGuard" in html)
check("public/index.html fetch POST /api/audit",
      b"fetch('/api/audit'" in html)
check("static/ sudah tidak ada", not (ROOT / "static").exists())
check("api/index.py sudah tidak ada", not (ROOT / "api" / "index.py").exists())

# 2. vercel.json: no __path anywhere, maxDuration 300 for api/audit.py,
# one plain rewrite /health -> /api/health (path rename only).
cfg = json.loads((ROOT / "vercel.json").read_text())
raw_cfg = (ROOT / "vercel.json").read_text()
check("vercel.json tanpa __path", "__path" not in raw_cfg)
check("vercel.json maxDuration audit 300",
      cfg.get("functions", {}).get("api/audit.py", {}).get("maxDuration") == 300)
check("vercel.json rewrite /health -> /api/health",
      cfg.get("rewrites") == [{"destination": "/api/health",
                                "source": "/health"}])

# 3. Health function, called at its native file path /api/health.
st, body = get(HEALTH_PORT, "/api/health")
check("GET /api/health -> 200 {\"ok\": true}",
      st == 200 and json.loads(body).get("ok") is True, body.decode())
st, body = get(HEALTH_PORT, "/nope")
check("GET /api/nope -> 404", st == 404, body.decode())
st, r, dt = post(HEALTH_PORT, "/api/health", {})
check("POST /api/health -> 405", st == 405, json.dumps(r))

# 4. Audit function: GET -> 405, invalid address -> 400.
st, body = get(AUDIT_PORT, "/api/audit")
check("GET /api/audit -> 405", st == 405, body.decode())
st, r, dt = post(AUDIT_PORT, "/api/audit", {"address": "0x123", "chain": "bsc"})
check("POST /api/audit alamat invalid -> 400",
      st == 400 and "error" in r, f"({st} {r})")

# 5. Live audits through the real handler (slow: public RPC latency).
st, r, dt = post(AUDIT_PORT, "/api/audit", {"address": WBNB, "chain": "bsc"})
check("POST /api/audit WBNB -> GO 100",
      st == 200 and r.get("verdict") == "GO" and r.get("score") == 100,
      f"verdict={r.get('verdict')} score={r.get('score')} "
      f"mode={r.get('explanation_mode')} time={dt:.1f}s")
check("WBNB explanation_mode heuristic",
      r.get("explanation_mode") == "heuristic")
check("WBNB meta int besar jadi string",
      all(not isinstance(v, int) or abs(v) <= 2 ** 53
          for v in (r.get("meta") or {}).values()))

st, r, dt = post(AUDIT_PORT, "/api/audit", {"address": USDC, "chain": "eth"})
titles = [f["title"] for f in r.get("findings", [])]
check("POST /api/audit USDC -> CAUTION 75",
      st == 200 and r.get("verdict") == "CAUTION" and r.get("score") == 75,
      f"verdict={r.get('verdict')} score={r.get('score')} "
      f"findings={titles} time={dt:.1f}s")
check("USDC temuan upgrade proxy",
      any("upgrade" in t.lower() for t in titles))
check("USDC tanpa temuan pause/mint",
      not any("pause" in t.lower() or "mint" in t.lower() for t in titles))

# 6. Local server (app.py) serves / and /health from public/.
st, body = get(LOCAL_PORT, "/")
check("app.py GET / -> 18906 byte", st == 200 and len(body) == 18906,
      f"({st} {len(body)} byte)")
st, body = get(LOCAL_PORT, "/health")
check("app.py GET /health -> 200 {\"ok\": true}",
      st == 200 and json.loads(body).get("ok") is True, body.decode())

for srv in (audit_srv, health_srv, local_srv):
    srv.shutdown()
print("NATIVE CHECK:", "SEMUA PASS" if not fails else f"GAGAL: {fails}")
sys.exit(1 if fails else 0)
