# SlayGuard Vercel restructure: native routing, no rewrites (5 Des 2026)

## Why

Two rewrite rounds failed in production even though local tests passed.
Proven cause: production PATH_INFO is /api/index (no .py), so the
`__path` query parameter the rewrite was supposed to carry never decided
anything. The rewrite plus environ parsing mechanism cannot be trusted
here, so it is gone. Routing now uses only mechanisms Vercel documents.

## Documented patterns used (vercel.com/docs, read 5 Des 2026)

1. File-based Python functions, `/docs/functions/runtimes/python/api-directory`
   (last updated 2026-08-12): "Without a detected Python framework
   preset, each `.py` file inside `/api` becomes a separate Vercel
   Function. Vercel serves each function at its file path. For example,
   `api/index.py` serves `/api`, and `api/users.py` serves `/api/users`."
   Supported handlers per file: `app` for an ASGI or WSGI application,
   `application` for a WSGI application, `handler` for a class that
   inherits from `BaseHTTPRequestHandler`.
2. Static files, `/docs/deployments/configure-a-build`: with framework
   preset Other, the output directory is `public` if it exists, otherwise
   the project root. So `public/index.html` is served at `/` with no
   function involved.
3. Python runtime, `/docs/functions/runtimes/python` (last updated
   2026-08-12): entrypoint names `app` / `application`; Python 3.12
   default; `excludeFiles` in vercel.json under `functions` to keep
   bundles small.
4. Hobby limits (verified 5 Des 2026, docs/functions/limitations):
   max function duration 300 seconds, default and maximum on Hobby.

## One deviation from the brief, and why it is required

The brief says: delete all rewrites, and api/health.py serves GET /health.
Those two cannot both hold. By the documented mapping above,
api/health.py natively serves /api/health, not /health. There is no
file-based way to serve the root path /health. So vercel.json keeps
exactly ONE rewrite, and it is a plain path rename:

```json
{"source": "/health", "destination": "/api/health"}
```

This is not the failed mechanism. The failed mechanism smuggled the
original path in a `__path` query parameter and made the function parse
its own environ to recover it. This rewrite carries no query parameter
and needs no environ parsing: Vercel's router resolves the destination
before invoking the function, so the function simply sees its own native
path /api/health. If the coordinator would rather have zero rewrites,
the alternative is to drop /health and serve only /api/health, but that
breaks the documented health-check URL (README, deploy steps, and the
user's own checks all use /health).

Framework preset note: the docs say a detected Python framework preset
takes precedence over file-based functions ("the framework application
handles all requests, and files under /api don't become separate Vercel
Functions"). This repo has no framework dependency (requirements.txt is
only requests==2.32.3), so no preset is detected and each api/*.py file
becomes its own function. The Vercel dashboard project must stay on the
generic Python / Other preset, not FastAPI / Flask / Django.

## Files

Added:
- `public/index.html`: byte-identical copy of the R2 UI
  (md5 e2e674bcee64c8aff129489a0a963f73, 18,906 bytes, verified BEFORE
  static/ was deleted; sha256
  0b8a2e7aae30b7b7890e398c395a228993cf7967e07b9238d15c7bb53942646a).
  Frontend already fetches POST /api/audit, unchanged.
- `api/audit.py`: `handler(BaseHTTPRequestHandler)`, POST /api/audit
  only. Calls analyze() + explain() unchanged, same JSON shape as
  app.py (big ints in meta as strings, explanation + explanation_mode).
  Other methods get 405, other paths 404.
- `api/health.py`: `handler(BaseHTTPRequestHandler)`, GET returns
  {"ok": true} for /api/health and /health. Other methods get 405.
- `tests/test_vercel_native.py`: calls the handler classes over real
  HTTP, exactly as Vercel invokes them; also checks the local server.

Deleted:
- `api/index.py` (WSGI catch-all plus __path parsing).
- `static/` (single UI source is now public/; no drift possible).
- `tests/test_vercel_wsgi.py` (tested the deleted rewrite shapes).

Changed:
- `vercel.json`: no more __path rewrites; functions api/audit.py
  (maxDuration 300, excludeFiles tests/docs) and api/health.py
  (excludeFiles tests/docs); one plain rewrite /health to /api/health.
- `app.py`: STATIC dir static/ to public/; routes unchanged.
- `README.md`: one line, static/index.html to public/index.html.
- `docs/vercel.md`: rewritten for the native architecture.

Untouched, as ordered: analyzer.py, llm.py, scoring logic, status file,
MEMORY.md. No private key, no gas, no paid step, no Vercel account
deploy, no Devpost submit.

## Local verification (5 Des 2026, VM)

- `python3 tests/test_vercel_native.py`: SEMUA PASS (see numbers in the
  coordinator report; WBNB GO 100, USDC CAUTION 75 with the upgrade
  proxy finding 0x3659cfe6, no pause/mint finding).
- Unit tests `tests/test_analyzer.py` via /tmp/run_unit_slay.py: 5/5 PASS.
- Live E2E `tests/live_e2e.py`: 4/4 PASS.
- Punctuation check clean, secret scan clean (see report).

## Push

HEAD baru: `bd7ee1b` ("Vercel native routing: per-route api functions +
public/, no rewrites"), terverifikasi via `git ls-remote origin main`.
Vercel redeploys automatically from main. Parent verifies live:
https://slayguard.vercel.app/ (200, R2 UI),
https://slayguard.vercel.app/health (200 {"ok": true}),
POST /api/audit WBNB and USDC from the UI.
