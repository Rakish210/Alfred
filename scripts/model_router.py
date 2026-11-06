"""Model router: select AI model by agent + difficulty, with fallback on errors."""
import argparse
import json
import logging
import os
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path("/opt/data")
ENV_PATH = BASE_DIR / ".env"
AUTH_PATH = BASE_DIR / "auth.json"

def _nous_token(env):
    # env
    for k in ("NOUS", "NOUS_API_KEY", "NOUS_TOKEN"):
        v = env.get(k) or os.environ.get(k)
        if v:
            return v
    # auth.json
    if AUTH_PATH.exists():
        try:
            data = json.loads(AUTH_PATH.read_text())
            prov = (data.get("providers") or {}).get("nous") or {}
            tok = prov.get("access_token") or prov.get("agent_key")
            if tok:
                return tok
        except Exception:
            pass
    return None
LOG_PATH = BASE_DIR / "cache" / "scratch" / "router.log"

NOUS_BASE_URL = "https://inference-api.nousresearch.com/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

MODEL_TABLE = {
    "Byte": {
        "Kolay": ("cohere/north-mini-code:free", ["google/gemma-4-31b-it", "reflection/beam-1.0-501b-a23b:free"]),
        "Orta": ("google/gemma-4-31b-it", ["reflection/beam-1.0-501b-a23b:free", "cohere/north-mini-code:free"]),
        "Zor": ("reflection/beam-1.0-501b-a23b", ["google/gemma-4-31b-it", "cohere/north-mini-code:free"]),
        "Çok Zor": ("google/gemma-4-31b-it", ["google/gemma-4-31b-it", "reflection/beam-1.0-501b-a23b"]),
    },
    "Davinci": {
        "Kolay": ("upstage/solar-mini4", ["google/gemma-4-26b-a4b-it", "google/gemma-4-31b-it"]),
        "Orta": ("google/gemma-4-26b-a4b-it", ["google/gemma-4-31b-it", "upstage/solar-mini4"]),
        "Zor": ("google/gemma-4-31b-it", ["google/gemma-4-26b-a4b-it", "upstage/solar-mini4"]),
        "Çok Zor": ("google/gemma-4-31b-it", ["google/gemma-4-31b-it", "google/gemma-4-26b-a4b-it"]),
    },
    "Nota": {
        "Kolay": ("google/gemma-4-26b-a4b-it", ["google/gemma-4-31b-it", "reflection/beam-1.0-501b-a23b"]),
        "Orta": ("google/gemma-4-31b-it", ["reflection/beam-1.0-501b-a23b", "google/gemma-4-26b-a4b-it"]),
        "Zor": ("reflection/beam-1.0-501b-a23b", ["google/gemma-4-31b-it", "google/gemma-4-26b-a4b-it"]),
        "Çok Zor": ("google/gemma-4-31b-it", ["google/gemma-4-31b-it", "reflection/beam-1.0-501b-a23b"]),
    },
    "Atlas": {
        "Kolay": ("stepfun/step-3.7-flash", ["upstage/solar-mini4", "google/gemma-4-31b-it"]),
        "Orta": ("upstage/solar-mini4", ["stepfun/step-3.7-flash", "google/gemma-4-31b-it"]),
        "Zor": ("google/gemma-4-26b-a4b-it", ["upstage/solar-mini4", "stepfun/step-3.7-flash"]),
        "Çok Zor": ("google/gemma-4-31b-it", ["google/gemma-4-26b-a4b-it", "upstage/solar-mini4"]),
    },
}


def _load_env():
    env = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    for k in ("OPENROUTER_API_KEY", "NOUS", "NOUS_API_KEY"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def _setup_logging():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("model_router")
    if not logger.handlers:
        handler = logging.FileHandler(LOG_PATH)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def _api_key(env, provider):
    if provider == "nous":
        return _nous_token(env)
    return env.get("OPENROUTER_API_KEY")


def _base_url(provider):
    return NOUS_BASE_URL if provider == "nous" else OPENROUTER_BASE_URL


def select_model(agent, difficulty, context_tokens=0, attempted=None):
    attempted = attempted or []
    if agent not in MODEL_TABLE:
        raise ValueError(f"Unknown agent: {agent}")
    if difficulty not in MODEL_TABLE[agent]:
        raise ValueError(f"Unknown difficulty: {difficulty}")
    primary, fallbacks = MODEL_TABLE[agent][difficulty]
    if primary in attempted:
        primary = None
        for m in fallbacks:
            if m not in attempted:
                primary = m
                break
    remaining = [m for m in fallbacks if m not in attempted and m != primary]
    if primary is None:
        primary = fallbacks[-1] if fallbacks else None
    return primary, remaining


def _chat_completion(base_url, api_key, model, prompt, max_tokens=512, timeout=30):
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("HTTP-Referer", "https://hermes-agent.nousresearch.com")
    req.add_header("X-Title", "Hermes Model Router")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode())
    choices = body.get("choices") or []
    if not choices:
        raise RuntimeError("No choices in response")
    return choices[0]["message"]["content"]


def call_model(agent, difficulty, prompt, context_tokens=0, attempted=None, max_tokens=512, timeout=30):
    logger = _setup_logging()
    env = _load_env()
    attempted = list(attempted or [])
    model, fallbacks = select_model(agent, difficulty, context_tokens=context_tokens, attempted=attempted)
    order = [model] + (fallbacks or [])
    seen = set()
    order = [m for m in order if not (m in seen or seen.add(m))]
    last_error = None
    for m in order:
        if m in attempted:
            continue
        providers = ["openrouter"]
        if _nous_token(env):
            providers = ["openrouter", "nous"]
        for prov in providers:
            key = _api_key(env, prov)
            if not key:
                continue
            try:
                logger.info("trying agent=%s diff=%s model=%s provider=%s", agent, difficulty, m, prov)
                text = _chat_completion(_base_url(prov), key, m, prompt, max_tokens=max_tokens, timeout=timeout)
                logger.info("success model=%s provider=%s", m, prov)
                return m, text, None
            except Exception as e:
                last_error = f"{type(e).__name__}: {e}"
                logger.warning("failed model=%s provider=%s err=%s", m, prov, last_error)
                continue
        attempted.append(m)
    return None, None, last_error


def _self_test():
    m, fb = select_model("Byte", "Zor")
    assert m == "reflection/beam-1.0-501b-a23b", m
    assert isinstance(fb, list)
    m2, fb2 = select_model("Byte", "Zor", attempted=[m])
    assert m2 != m
    print("self-test OK:", m, fb)


def main():
    parser = argparse.ArgumentParser(description="Model router CLI")
    parser.add_argument("--agent", default="Byte")
    parser.add_argument("--difficulty", default="Kolay")
    parser.add_argument("--prompt", default="say hi")
    parser.add_argument("--context-tokens", type=int, default=0)
    parser.add_argument("--list-providers", action="store_true")
    args = parser.parse_args()
    if args.list_providers:
        env = _load_env()
        print("openrouter:", bool(env.get("OPENROUTER_API_KEY")))
        print("nous:", bool(_nous_token(env)))
        return
    model, text, err = call_model(args.agent, args.difficulty, args.prompt, context_tokens=args.context_tokens)
    if err:
        print(f"ERROR: {err}")
        sys.exit(1)
    print(f"MODEL: {model}")
    print(text)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
    else:
        main()
