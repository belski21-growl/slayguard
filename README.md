# SlayGuard AI: SLAY HACKS 2026

**An AI copilot that checks the safety of an EVM smart contract before you interact with it (mint / approve / buy).**
Paste a contract address, SlayGuard reads on-chain state and analyzes the bytecode, then gives you a verdict
**GO / CAUTION / HOLD**, a risk score, and a plain-English explanation.

## Why this exists

Our team audits BSC contracts every day using EVM audit skills, but ordinary users do not have those skills, and one wrong mint or approve click can drain a wallet. SlayGuard turns our internal audit workflow into a public product: an on-chain heuristic engine (reads bytecode, owner, supply, and dangerous functions such as pause, mint, setBaseURI, withdraw, and proxy upgrades) plus an LLM that translates the findings into plain English and a plan of action (what is safe, what to check first). Read-only, no private key, no gas, so the demo is safe in front of judges.

## How it works (the AI part)

1. **Heuristic engine (`analyzer.py`)**: calls public RPC endpoints (`eth_getCode`, `eth_getStorageAt`, `eth_call`) to read the deployed bytecode and live state, scans the bytecode for known 4-byte function selectors, detects EIP-1967 proxies, reads owner / name / symbol / supply, and scores the contract 0-100 (higher is safer). GO is 80+, CAUTION is 55-79, HOLD is below 55 (or an address with no bytecode, which is a wallet, not a contract).
2. **LLM explainer (`llm.py`, optional)**: an OpenAI-compatible chat API turns the machine findings into a short explanation and one next action. The API key comes only from environment variables and is never written to a file, log, or response. Without a key, a labelled heuristic template explains the verdict and the app still works fully.
3. **Owner power, explained, not just scored**: functions like pause, mint, or upgrade are capabilities, not proof of fraud. Even USDC, a fully legitimate stablecoin, has pause, mint, and upgrade powers, so it scores CAUTION (75/100). The UI says so in plain English: CAUTION means "check who the owner is before you interact", not "this is a scam".

## Run it (no API key needed, heuristic mode)

```bash
git clone https://github.com/belski21-growl/slayguard.git
cd slayguard
pip install -r requirements.txt
python3 app.py            # server at http://127.0.0.1:8765
```

Open `http://127.0.0.1:8765`, paste a BSC or Ethereum contract address, click **Audit**.
Try: WBNB on BSC `0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c` (GO) or USDC on Ethereum `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48` (CAUTION).

## AI mode (LLM, optional, key from env only, never hardcoded)

```bash
export SLAY_LLM_BASE_URL="https://api.example.com/v1"   # any OpenAI-compatible endpoint
export SLAY_LLM_API_KEY="..."                            # your own key
export SLAY_LLM_MODEL="deepseek-v4.1-flash"
python3 app.py
```

Without a key, the verdict explanation comes from the heuristic template (clearly labelled in the UI).
With a key, the LLM writes the explanation and recommendation from the engine findings.

## Deploy (Render free tier)

The repo includes `render.yaml`. In the Render dashboard: New, Web Service, pick this repo, Render reads `render.yaml` and starts the app with `python3 app.py`. The server binds `0.0.0.0` and uses the `$PORT` environment variable. Set the optional `SLAY_LLM_BASE_URL`, `SLAY_LLM_API_KEY`, and `SLAY_LLM_MODEL` variables in the Render dashboard if you want LLM explanations on the live demo.

## Tests

```bash
python3 -m pytest tests/test_analyzer.py -q   # unit tests (offline fixtures)
python3 tests/live_e2e.py                     # live end-to-end test against public RPC (BSC + ETH)
```

Results verified 5 Dec 2026: unit tests **5/5 PASS**; live end-to-end **4/4 PASS** (WBNB on BSC GO 100/100; burn address, an EOA, HOLD 0; USDC on Ethereum CAUTION 75, one finding: proxy upgrade; invalid address rejected). HTTP end-to-end PASS: `GET /health` returns ok, `POST /api/audit` returns WBNB GO 100 and USDC CAUTION 75, and the UI is served.

## Architecture

- `app.py`: Python standard library HTTP server, serves the UI and the `/api/audit` endpoint. Binds `0.0.0.0:$PORT`.
- `analyzer.py`: reads on-chain data from public RPC endpoints, analyzes bytecode, scores the contract.
- `llm.py`: OpenAI-compatible LLM adapter (key from env) plus template fallback.
- `public/index.html`: single-page UI (English, responsive, one-screen verdict). Vercel serves it directly from `public/`; the local server serves the same file.
- `tests/`: unit tests plus live end-to-end test.
- `render.yaml`: Render free tier deployment config.

## Limits

- Heuristics read bytecode selectors, they cannot see off-chain behavior, team reputation, or hidden logic in an upgradeable implementation. A GO verdict is not a guarantee, and a CAUTION verdict is not an accusation.
- Public RPC endpoints can be slow or rate-limited; the analyzer retries across several endpoints per chain.
- SlayGuard is not financial advice. Always do your own research.
