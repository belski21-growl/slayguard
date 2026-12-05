"""LLM explainer - OpenAI-compatible chat API, key ONLY from env.

Env: SLAY_LLM_BASE_URL, SLAY_LLM_API_KEY, SLAY_LLM_MODEL.
Without a key -> template fallback (labelled 'heuristic'), app still works fully.
The key is NEVER written to a file / log / response.
"""
import os

import requests


def explain(result):
    """Return (text, mode) - mode 'llm' or 'heuristic'."""
    key = os.environ.get("SLAY_LLM_API_KEY", "").strip()
    base = os.environ.get("SLAY_LLM_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("SLAY_LLM_MODEL", "deepseek-v4.1-flash-free").strip()
    if not key or not base:
        return _template(result), "heuristic"

    verdict = result["verdict"]
    lines = [f"- [{f['severity']}] {f['title']}: {f['detail']}"
             for f in result["findings"]] or ["- No findings."]
    prompt = (
        "You are a smart contract security assistant. Explain this audit result "
        "to a non-technical user in English, in at most 6 short sentences: what "
        "the risks are, what is safe, and 1 action to take before interacting.\n"
        f"Address: {result['address']} ({result['chain']}), score {result['score']}/100, "
        f"verdict {verdict}.\nFindings:\n" + "\n".join(lines)
    )
    try:
        r = requests.post(f"{base}/chat/completions", json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3, "max_tokens": 400,
        }, timeout=60)
        data = r.json()
        text = data["choices"][0]["message"]["content"].strip()
        return text, "llm"
    except Exception as e:  # noqa: BLE001 - safe fallback
        t = _template(result)
        return t + f"\n\n(LLM failed: {type(e).__name__}, showing the heuristic explanation.)", "heuristic"


def _template(result):
    v = result["verdict"]
    n = len(result["findings"])
    if v == "GO":
        s = (f"Score {result['score']}/100, no high-risk findings. "
             "This contract looks safe for standard interactions.")
    elif v == "CAUTION":
        s = (f"Score {result['score']}/100, {n} finding(s). You can still interact, "
             "but read the findings below first and do not approve unlimited spending.")
    else:
        s = (f"Score {result['score']}/100, HOLD. There is a serious risk in the "
             "findings below. Do not mint or approve anything until the risk is clear.")
    if n == 0:
        s += (" Next step: no risky functions were found, so there is nothing "
              "to check above; standard precautions still apply.")
    else:
        s += " Next step: check the owner and the risky functions above; if the owner is unknown, do not proceed."
    return s
