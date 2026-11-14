#!/usr/bin/env python3
"""LiteLLM / OmniRoute / direkt sağlayıcı karşılaştırma benchmark'u.

Amaç: Aynı yükleri üç hat üzerinden koşturup gecikme, token, hata/kota ve
fallback davranışını karşılaştırmak.

Yollar:
  - direct_gemini     : Google AI Studio (generateContent), gemini-3.1-flash-lite
  - direct_openrouter : OpenRouter (/v1/chat/completions), google/gemini-3.1-flash-lite
  - omniroute         : http://omniroute:20128, combo/hermes-fast
  - litellm           : http://litellm:4000, gemini-fast

Çalıştırma (örnek):
    set -a; . /opt/data/.env; set +a
    export OMNIROUTE_API_KEY=$(ssh -p 22 -i /opt/data/.ssh/id_ed25519 \
        deploy@187.126.16.113 'cat /opt/omniroute-trial/hermes.key')
    python3 litellm_karsilastirma_bench.py sonuc.json

Anahtarlar ortam değişkenlerinden (veya /opt/data/.env'den) okunur; hiçbir
anahtar ekrana basılmaz.
"""

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

GEMINI_MODEL = "gemini-3.1-flash-lite"
OR_MODEL = "google/gemini-3.1-flash-lite"
OMNIRoute_URL = "http://omniroute:20128/v1/chat/completions"
LITELLM_URL = "http://litellm:4000/v1/chat/completions"
LITELLM_KEY = os.environ.get("LITELLM_MASTER_KEY", "sk-litellm-trial-20128")
OMNIRoute_MODEL = "combo/hermes-fast"
N_REPEAT = 5
TIMEOUT_S = 120


def get_env(name):
    v = os.environ.get(name)
    if v:
        return v
    path = "/opt/data/.env"
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"eksik ortam degiskeni: {name}")


GOOGLE_API_KEY = get_env("GOOGLE_API_KEY")
OPENROUTER_API_KEY = get_env("OPENROUTER_API_KEY")
OMNI_KEY = get_env("OMNIROUTE_API_KEY")


def http_post(url, body, headers, timeout=TIMEOUT_S):
    """(status, raw_body, ms, headers) döner; hatalarda status=-1."""
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode(errors="replace")
            hs = {k.lower(): v for k, v in resp.headers.items() if k.lower().startswith("x-")}
            return resp.status, raw, (time.monotonic() - t0) * 1000.0, hs
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="replace")
        hs = {k.lower(): v for k, v in exc.headers.items() if k.lower().startswith("x-")} if exc.headers else {}
        return exc.code, raw, (time.monotonic() - t0) * 1000.0, hs
    except Exception as exc:  # noqa: BLE001 - ağ hatalarını kayda geçir
        return -1, f"{type(exc).__name__}: {exc}", (time.monotonic() - t0) * 1000.0, {}


def _err_from(raw, limit=220):
    try:
        d = json.loads(raw)
    except Exception:
        return raw[:limit]
    if isinstance(d, dict) and "error" in d:
        e = d["error"]
        if isinstance(e, dict):
            return str(e.get("message", e))[:limit]
        return str(e)[:limit]
    return raw[:limit]


def parse_openai(raw):
    try:
        d = json.loads(raw)
    except Exception:
        return {"error": _err_from(raw)}
    choices = d.get("choices") or []
    content = None
    finish = None
    if choices:
        content = ((choices[0].get("message") or {}).get("content"))
        finish = choices[0].get("finish_reason")
    u = d.get("usage") or {}
    return {
        "text": (content or "")[:120],
        "prompt_tokens": u.get("prompt_tokens"),
        "completion_tokens": u.get("completion_tokens"),
        "total_tokens": u.get("total_tokens"),
        "model": d.get("model"),
        "finish_reason": finish,
        "error": None,
    }


def parse_gemini(raw):
    try:
        d = json.loads(raw)
    except Exception:
        return {"error": _err_from(raw)}
    if "error" in d:
        e = d["error"]
        code = e.get("code")
        status = e.get("status", "")
        return {"error": f"{code} {status}: {str(e.get('message', ''))[:200]}"}
    cand = d.get("candidates") or []
    parts = []
    if cand:
        for p in ((cand[0].get("content") or {}).get("parts") or []):
            if p.get("text"):
                parts.append(p["text"])
    u = d.get("usageMetadata") or {}
    return {
        "text": " ".join(parts)[:120],
        "prompt_tokens": u.get("promptTokenCount"),
        "completion_tokens": u.get("candidatesTokenCount"),
        "total_tokens": u.get("totalTokenCount"),
        "cached_tokens": u.get("cachedContentTokenCount"),
        "model": GEMINI_MODEL,
        "finish_reason": cand[0].get("finishReason") if cand else None,
        "error": None,
    }


def call_gemini(prompt, max_tokens):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GOOGLE_API_KEY}"
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens},
    }
    st, raw, ms, hs = http_post(url, body, {"Content-Type": "application/json"})
    rec = parse_gemini(raw) if st == 200 else {
        "text": None, "prompt_tokens": None, "completion_tokens": None,
        "total_tokens": None, "model": None, "finish_reason": None,
        "error": f"HTTP {st}: {_err_from(raw)}",
    }
    rec.update(status=st, ms=round(ms, 1), headers=hs)
    return rec


def call_chat(url, model, api_key, prompt, max_tokens, tag):
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if tag == "direct_openrouter":
        headers["HTTP-Referer"] = "https://alfredx.local/bench"
        headers["X-Title"] = "alfredx-bench"
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens}
    st, raw, ms, hs = http_post(url, body, headers)
    rec = parse_openai(raw) if st == 200 else {
        "text": None, "prompt_tokens": None, "completion_tokens": None,
        "total_tokens": None, "model": None, "finish_reason": None,
        "error": f"HTTP {st}: {_err_from(raw)}",
    }
    rec.update(status=st, ms=round(ms, 1), headers=hs)
    return rec


def long_prompt():
    lines = []
    for i in range(120):
        lines.append(
            f"[2026-11-14 09:{i % 60:02d}:{(i * 7) % 60:02d}] INFO servis=otomasyon "
            f"durum={'ok' if i % 7 else 'retry'} gecikme_ms={120 + i} istek_id=REQ-{i:04d} "
            f"meta={{'adim':{i % 12},'sonuc':'basarili','kontrol':true,'modul':'bildirim'}}"
        )
    return (
        "Aşağıdaki servis logundan yararlanarak soruyu yanıtla. "
        "Soru: Bu oturumda durumu 'ok' olan istek sayısı kaçtır? Sadece sayıyı yaz.\n\n"
        + "\n".join(lines)
    )


WORKLOADS = [
    {"id": "W1_kisa", "prompt": "Sadece sayıyı yaz: 17*23?", "max_tokens": 20},
    {
        "id": "W2_orta",
        "prompt": (
            "Aşağıdaki metni en fazla 3 cümleyle özetle:\n\n"
            "Tezgâh üretiminde otomasyon yatırımı başlangıçta yüksek maliyetli görünse de "
            "uzun vadede işçilik hatalarını ve fire oranını azaltır. Düzenli bakım yapılan "
            "bir hattın arıza süresi, bakım planlaması yapılmayan hattınkinden belirgin "
            "şekilde kısadır. Üretim verilerinin gerçek zamanlı izlenmesi, darboğaz "
            "noktalarının erken tespit edilmesini sağlar. Ayrıca operatörler tekrarlayan "
            "fiziksel işlerden ziyade kalite kontrol ve süreç iyileştirme ile ilgilenir. "
            "Bu geçişin en kritik adımı, mevcut süreçlerin dijital ikizlerinin "
            "oluşturularak simüle edilmesidir. Simülasyon ortamında yapılan testler, "
            "gerçek hatta durdurma riskini ortadan kaldırır. Çıktı kalitesindeki sapmalar "
            "istatistiki proses kontrolü ile izlenir ve tolerans sınırları aşıldığında "
            "otomatik uyarı üretilir. Sonuç olarak otomasyon, sadece hız değil, "
            "tutarlılık ve izlenebilirlik sağlar."
        ),
        "max_tokens": 200,
    },
    {"id": "W3_uzun", "prompt": long_prompt(), "max_tokens": 20},
]

PATHS = [
    ("direct_gemini", "Google AI Studio (direkt)", GEMINI_MODEL),
    ("direct_openrouter", "OpenRouter (direkt)", OR_MODEL),
    ("omniroute", "OmniRoute", OMNIRoute_MODEL),
    ("litellm", "LiteLLM", "gemini-fast"),
]


def run_path(tag, label, model, wl):
    if tag == "direct_gemini":
        return call_gemini(wl["prompt"], wl["max_tokens"])
    if tag == "direct_openrouter":
        return call_chat("https://openrouter.ai/api/v1/chat/completions", model, OPENROUTER_API_KEY, wl["prompt"], wl["max_tokens"], tag)
    if tag == "omniroute":
        return call_chat(OMNIRoute_URL, model, OMNI_KEY, wl["prompt"], wl["max_tokens"], tag)
    if tag == "litellm":
        return call_chat(LITELLM_URL, model, LITELLM_KEY, wl["prompt"], wl["max_tokens"], tag)
    raise ValueError(tag)


def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def summarize(records):
    ok = [r for r in records if r["status"] == 200]
    lats = [r["ms"] for r in ok]
    out = {
        "n_toplam": len(records),
        "n_basarili": len(ok),
        "n_hata": len(records) - len(ok),
        "avg_ms": round(statistics.mean(lats), 0) if lats else None,
        "p50_ms": round(statistics.median(lats), 0) if lats else None,
        "p95_ms": round(pct(lats, 0.95), 0) if lats else None,
        "min_ms": round(min(lats), 0) if lats else None,
        "max_ms": round(max(lats), 0) if lats else None,
        "toplam_prompt_token": sum(r["prompt_tokens"] or 0 for r in ok) or None,
        "toplam_completion_token": sum(r["completion_tokens"] or 0 for r in ok) or None,
        "ortalama_prompt_token": round(statistics.mean([r["prompt_tokens"] for r in ok if r["prompt_tokens"]]), 0) if ok else None,
        "hatalar": sorted({r["error"][:160] for r in records if r["error"]}),
        "yanit_metniornek": ok[0]["text"] if ok else None,
        "donen_model": ok[0]["model"] if ok else None,
    }
    return out


def main():
    results = {}
    for tag, label, model in PATHS:
        results[tag] = {"label": label, "model": model, "workloads": {}}
        for wl in WORKLOADS:
            recs = []
            for _ in range(N_REPEAT):
                rec = run_path(tag, label, model, wl)
                recs.append(rec)
            results[tag]["workloads"][wl["id"]] = {
                "karakter": len(wl["prompt"]),
                "kayitlar": recs,
            }

    stats = {}
    for tag in results:
        stats[tag] = {}
        all_recs = []
        for wl_id, blk in results[tag]["workloads"].items():
            stats[tag][wl_id] = summarize(blk["kayitlar"])
            all_recs.extend(blk["kayitlar"])
        stats[tag]["genel"] = summarize(all_recs)

    # Ek testler: fallback / kota / kimlik
    extra = {}
    wl1 = WORKLOADS[0]
    fb = []
    for _ in range(2):
        fb.append(call_chat(LITELLM_URL, "quota-primary", LITELLM_KEY, wl1["prompt"], wl1["max_tokens"], "litellm"))
    extra["litellm_fallback_quota_primary"] = fb

    extra["litellm_fallback_yok_openrouter"] = [
        call_chat(LITELLM_URL, "openrouter-gemini", LITELLM_KEY, wl1["prompt"], wl1["max_tokens"], "litellm")
    ]
    extra["litellm_yanlis_anahtar"] = [
        call_chat(LITELLM_URL, "gemini-fast", "sk-yanlis-anahtar", wl1["prompt"], wl1["max_tokens"], "litellm")
    ]

    payload = {
        "meta": {
            "zaman": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            "n_tekrar": N_REPEAT,
            "timeout_s": TIMEOUT_S,
            "modeller": {
                "gemini_direct": GEMINI_MODEL,
                "openrouter_direct": OR_MODEL,
                "omniroute": OMNIRoute_MODEL,
                "litellm": "gemini-fast",
            },
        },
        "istatistik": stats,
        "ekstra": extra,
        "ham": results,
    }

    out_path = sys.argv[1] if len(sys.argv) > 1 else None
    text = json.dumps(payload, ensure_ascii=False, indent=1)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
