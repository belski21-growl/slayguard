"""Local verification of the Vercel WSGI entrypoint (api/index.py).

Serves the app with wsgiref on 127.0.0.1:8791 and checks:
  /health, / (index.html), /api/audit WBNB (expect GO 100),
  /api/audit USDC (expect CAUTION 75, upgrade proxy finding),
  and the Vercel rewrite shape (PATH_INFO=/api/index.py + __path query).
Times every audit call. No key in env, so explanation_mode is heuristic.
"""
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).parent.parent))
from api.index import app  # noqa: E402

PORT = 8791
srv = make_server("127.0.0.1", PORT, app)
t = threading.Thread(target=srv.serve_forever, daemon=True)
t.start()

WBNB = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"


def get(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=120) as r:
        return r.status, r.headers.get_content_type(), r.read()


def post(path, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=180) as r:
        dt = time.monotonic() - t0
        return r.status, json.loads(r.read()), dt


fails = []

st, ct, body = get("/health")
print(f"GET /health -> {st} {ct} {body.decode()}")
if st != 200 or json.loads(body).get("ok") is not True:
    fails.append("health")

st, ct, body = get("/")
print(f"GET / -> {st} {ct} {len(body)} bytes")
if st != 200 or b"SlayGuard" not in body:
    fails.append("index")

# Vercel rewrite shape: PATH_INFO is the function file, path in __path.
st, ct, body = get("/api/index.py?__path=/health")
print(f"GET /api/index.py?__path=/health -> {st} {body.decode()}")
if st != 200 or json.loads(body).get("ok") is not True:
    fails.append("rewrite-health")

# Production shape (live 404, 5 Des): PATH_INFO=/api/index WITHOUT .py,
# __path must still win whatever PATH_INFO looks like.
st, ct, body = get("/api/index?__path=/")
print(f"GET /api/index?__path=/ -> {st} {ct} {len(body)} bytes")
if st != 200 or b"SlayGuard" not in body:
    fails.append("prod-root")

st, ct, body = get("/api/index?__path=/health")
print(f"GET /api/index?__path=/health -> {st} {body.decode()}")
if st != 200 or json.loads(body).get("ok") is not True:
    fails.append("prod-health")

st, ct, body = get("/api/index.py?__path=/health")
print(f"GET /api/index.py?__path=/health -> {st} {body.decode()}")
if st != 200 or json.loads(body).get("ok") is not True:
    fails.append("prod-health-py")

# Function path itself, no __path at all -> site root.
st, ct, body = get("/api/index")
print(f"GET /api/index -> {st} {ct} {len(body)} bytes")
if st != 200 or b"SlayGuard" not in body:
    fails.append("prod-root-noquery")

st, r, dt = post("/api/audit", {"address": WBNB, "chain": "bsc"})
print(f"POST /api/audit WBNB -> {st} verdict={r.get('verdict')} "
      f"score={r.get('score')} mode={r.get('explanation_mode')} "
      f"findings={len(r.get('findings', []))} time={dt:.2f}s")
if not (r.get("verdict") == "GO" and r.get("score") == 100):
    fails.append("wbnb")

st, r, dt = post("/api/audit", {"address": USDC, "chain": "eth"})
titles = [f["title"] for f in r.get("findings", [])]
print(f"POST /api/audit USDC -> {st} verdict={r.get('verdict')} "
      f"score={r.get('score')} mode={r.get('explanation_mode')} "
      f"findings={titles} time={dt:.2f}s")
if not (r.get("verdict") == "CAUTION" and r.get("score") == 75):
    fails.append("usdc-verdict")
if not any("upgrade" in t.lower() for t in titles):
    fails.append("usdc-upgrade-finding")
if any("pause" in t.lower() or "mint" in t.lower() for t in titles):
    fails.append("usdc-wrong-finding")

st, r, dt = post("/api/index.py?__path=/api/audit",
                 {"address": WBNB, "chain": "bsc"})
print(f"POST rewrite-shape WBNB -> {st} verdict={r.get('verdict')} "
      f"score={r.get('score')} time={dt:.2f}s")
if not (r.get("verdict") == "GO" and r.get("score") == 100):
    fails.append("rewrite-audit")

st, r, dt = post("/api/index?__path=/api/audit",
                 {"address": WBNB, "chain": "bsc"})
print(f"POST prod-shape WBNB -> {st} verdict={r.get('verdict')} "
      f"score={r.get('score')} time={dt:.2f}s")
if not (r.get("verdict") == "GO" and r.get("score") == 100):
    fails.append("prod-audit")

srv.shutdown()
print("WSGI CHECK:", "SEMUA PASS" if not fails else f"GAGAL: {fails}")
sys.exit(1 if fails else 0)
