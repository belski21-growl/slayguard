"""SlayGuard AI - Vercel entrypoint (WSGI).

Wraps the existing logic (analyzer.py + llm.py) unchanged, so the app
that runs locally on app.py runs as-is as a Vercel Function.

Routes:
  GET  /            -> static/index.html
  GET  /index.html  -> static/index.html
  GET  /health      -> {"ok": true}
  POST /api/audit   -> analyze(address, chain) + explain(), same as app.py
  GET  /<file>      -> matching file under static/, if it exists

Path resolution: Vercel rewrites (see vercel.json) send every request to
this file. Depending on the runtime, PATH_INFO is then either the original
request path or this file's own path (/api/index.py or /api/index); in the
second case the original path arrives as the __path query parameter set by
the rewrite, and this app reads it from there. __path wins whenever it is
present, whatever PATH_INFO looks like. Direct local runs via wsgiref
set PATH_INFO to the real path, so both shapes work.

No API key is read from or written to any file here. llm.explain() reads
SLAY_LLM_API_KEY only from the environment and falls back to the
heuristic template when it is absent, exactly like the local server.
"""
import json
import mimetypes
import sys
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analyzer import analyze  # noqa: E402
from llm import explain  # noqa: E402

STATIC = ROOT / "static"


def _resolve_path(environ):
    # __path wins ALWAYS when present: it is the only trustworthy source
    # of the original request path from the vercel.json rewrite, whatever
    # shape PATH_INFO takes in production (/api/index.py or /api/index).
    qs = parse_qs(environ.get("QUERY_STRING") or "")
    orig = (qs.get("__path") or [None])[0]
    if orig:
        path = orig
    else:
        path = environ.get("PATH_INFO") or "/"
        if path.startswith("/api/index"):
            # Request hit the function file itself (/api/index, with or
            # without .py) with no __path: that is the function path,
            # not a route, so it means the site root.
            path = "/"
    if not path.startswith("/"):
        path = "/" + path
    return path


def _read_body(environ):
    try:
        n = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        n = 0
    if n <= 0:
        return b""
    return environ["wsgi.input"].read(n)


def _json(start_response, code, obj):
    raw = json.dumps(obj).encode()
    start_response(f"{code} { _status_text(code)}", [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(raw))),
    ])
    return [raw]


def _status_text(code):
    return {200: "OK", 400: "Bad Request", 404: "Not Found",
            405: "Method Not Allowed", 500: "Internal Server Error"}.get(code, "OK")


def _serve_file(start_response, path):
    raw = path.read_bytes()
    ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    start_response("200 OK", [
        ("Content-Type", ctype),
        ("Content-Length", str(len(raw))),
    ])
    return [raw]


def app(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = _resolve_path(environ)

    if method == "GET" and path in ("/", "/index.html"):
        return _serve_file(start_response, STATIC / "index.html")

    if method == "GET" and path == "/health":
        return _json(start_response, 200, {"ok": True})

    if path == "/api/audit":
        if method != "POST":
            return _json(start_response, 405, {"error": "method not allowed"})
        try:
            payload = json.loads(_read_body(environ) or b"{}")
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
            return _json(start_response, 200, result)
        except ValueError as e:
            return _json(start_response, 400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            return _json(start_response, 500,
                         {"error": f"audit failed: {type(e).__name__}: {e}"})

    if method == "GET":
        # Any other static asset under static/ (favicon, css, js, ...).
        candidate = (STATIC / path.lstrip("/")).resolve()
        if candidate.is_file() and str(candidate).startswith(str(STATIC.resolve())):
            return _serve_file(start_response, candidate)

    return _json(start_response, 404, {"error": "not found"})
