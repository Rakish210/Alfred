#!/usr/bin/env python3
"""Kısa maliyet raporu: state.db'deki GERÇEK kullanımdan, UTC+7 bazında.

Kurallar:
  * Uydurma birim fiyat YOK. Maliyet yalnızca DB'deki actual_cost_usd /
    estimated_cost_usd alanlarından gelir.
  * ":free" modeller ve Şef onaylı ücretsiz-kota kanalları (aşağıda
    FREE_TIER_LANES) ücretli hesaba KATILMAZ; tarife tahmini ayrıca ve
    açıkça "faturalanmadı" olarak belirtilir.
  * Google AI Studio ücretsiz kotası kaynağı: 28.11.2026 Şef bildirimi +
    errors.log'ta GOOGLE_API_KEY için "generate_content_free_tier_requests"
    429 (kota tükendi) kanıtı. Faturalandırma açılırsa FREE_TIER_LANES'ten
    kaldırılmalı; actual_cost_usd > 0 olan satır zaten otomatik ücretli sayılır.
  * Veritabanı her zaman salt-okunur (mode=ro) açılır.
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys

DEFAULT_DB = "/opt/data/state.db"
TZ7 = dt.timezone(dt.timedelta(hours=7))  # Kazakistan, UTC+7
HERMES_DIR = "/opt/hermes"
VENV_PY = os.path.join(HERMES_DIR, ".venv", "bin", "python")
TR_MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
PRICE_SOURCES = (
    "/opt/hermes/agent/usage_pricing.py (gömülü official_docs_snapshot: _OFFICIAL_DOCS_PRICING)",
    "/opt/hermes/hermes_cli/models_pricing.py",
    "/opt/hermes/hermes_cli/model_cost_guard.py",
)

# (billing_provider, base_url içeren parça) -> raporda gösterilecek ad.
# Yalnızca Şef tarafından ücretsiz kota olduğu doğrulanmış kanallar buraya girer.
FREE_TIER_LANES = (
    ("gemini", "generativelanguage.googleapis.com", "Google AI Studio ücretsiz kota"),
)

_PRICE_PROBE = r'''
import json, sys
sys.path.insert(0, "/opt/hermes")
from agent import usage_pricing as up
model, provider, base_url = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    route = up.resolve_billing_route(model, provider=provider or None, base_url=base_url or None)
    entry = up._lookup_official_docs_pricing(route)
except Exception as exc:
    print(json.dumps({"found": False, "error": str(exc)}))
    raise SystemExit(0)
print(json.dumps({"found": entry is not None,
                  "version": (entry.pricing_version or entry.source or "") if entry else ""}))
'''

_tariff_cache = {}


def lookup_tariff(model, provider, base_url):
    """Yerel Hermes fiyat tablosundan sürüm adı; bulunamazsa bilinmiyor."""
    key = (model or "", provider or "", base_url or "")
    if key in _tariff_cache:
        return _tariff_cache[key]
    result = {"found": False, "version": ""}
    for py in (VENV_PY, sys.executable):
        if not py or not os.path.exists(py):
            continue
        try:
            proc = subprocess.run(
                [py, "-c", _PRICE_PROBE, key[0], key[1], key[2]],
                capture_output=True, text=True, timeout=20,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                result = json.loads(proc.stdout.strip().splitlines()[-1])
                if result.get("found"):
                    break
        except Exception as exc:
            result = {"found": False, "version": ""}
    _tariff_cache[key] = result
    return result


def is_free(model):
    return (model or "").strip().lower().endswith(":free")


def free_tier_lane(row):
    """Ücretsiz kota kanalıysa kısa adı, değilse None döner."""
    try:
        if float(row["actual_cost_usd"] or 0) > 0:
            return None  # gerçek fatura varsa ücretsiz sayma
    except (TypeError, ValueError):
        pass
    provider = (row["billing_provider"] or "").strip().lower()
    base = (row["billing_base_url"] or "").strip().lower()
    for lane_provider, lane_base, label in FREE_TIER_LANES:
        if provider == lane_provider and lane_base in base:
            return label
    return None


def row_cost(row):
    """Önce actual_cost_usd, yoksa estimated_cost_usd; ikisi de yoksa 0."""
    for field in ("actual_cost_usd", "estimated_cost_usd"):
        try:
            val = row[field]
        except (KeyError, IndexError, TypeError):
            val = None
        if val is None:
            continue
        try:
            num = float(val)
        except (TypeError, ValueError):
            continue
        if num != 0.0:
            return num, field
    return 0.0, None


def fmt_tokens(n):
    return f"{int(n or 0):,}".replace(",", ".")


def fmt_tz(epoch):
    return dt.datetime.fromtimestamp(epoch, TZ7).strftime("%d.%m.%Y %H:%M")


def fmt_turkish_date(d):
    return f"{d.day} {TR_MONTHS[d.month - 1]} {d.year}"


def open_db(path):
    if not os.path.exists(path):
        return None, f"DB bulunamadi: {path}"
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        con.execute("SELECT 1 FROM session_model_usage LIMIT 1")
        return con, None
    except Exception as exc:
        return None, f"DB okunamadi: {exc}"


def fetch_rows(con):
    if not con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_model_usage'"
    ).fetchone():
        return []
    return list(con.execute(
        "SELECT model, billing_provider, billing_base_url, api_call_count, "
        "input_tokens, output_tokens, reasoning_tokens, cache_read_tokens, cache_write_tokens, "
        "actual_cost_usd, estimated_cost_usd, cost_status, cost_source, last_seen "
        "FROM session_model_usage"
    ).fetchall())


def render_section(title, rows):
    """Başlık + en fazla 2 satır özet üretir."""
    tin = tout = calls = unknown_status = 0
    total_cost = 0.0
    paid = {}       # (model, provider) -> {cost, calls, base, source}
    free_models = {}  # model -> çağrı
    lanes = {}      # kota adı -> {calls, estimate}

    for row in rows:
        c = row["api_call_count"] or 0
        calls += c
        tin += row["input_tokens"] or 0
        tout += row["output_tokens"] or 0
        status = (row["cost_status"] or "").strip().lower()
        if status in ("", "null", "unknown"):
            unknown_status += 1
        cost, source_field = row_cost(row)
        lane = free_tier_lane(row)
        if lane:
            acc = lanes.setdefault(lane, {"calls": 0, "estimate": 0.0})
            acc["calls"] += c
            acc["estimate"] += cost  # tarife tahmini; fatura değil
            continue
        if is_free(row["model"]):
            free_models[row["model"]] = free_models.get(row["model"], 0) + c
            total_cost += cost
            continue
        k = (row["model"], row["billing_provider"] or "-")
        acc = paid.setdefault(k, {"cost": 0.0, "calls": 0, "base": row["billing_base_url"] or ""})
        acc["cost"] += cost
        acc["calls"] += c
        total_cost += cost

    head = (f"{title}: {len(rows)} satır / {calls} çağrı | "
            f"girdi {fmt_tokens(tin)}, çıktı {fmt_tokens(tout)} | ücretli maliyet ${total_cost:.4f}")

    details = []
    if lanes:
        parts = []
        for label, acc in sorted(lanes.items()):
            parts.append(f"{label} {acc['calls']} çağrı (${acc['estimate']:.4f} tarife tahmini, fatura yok)")
        details.append("Ücretsiz kota: " + "; ".join(parts))
    if free_models:
        top_model, top_calls = max(free_models.items(), key=lambda kv: kv[1])
        details.append(f":free modeller: {len(free_models)} model / "
                       f"{sum(free_models.values())} çağrı (en çok: {top_model} {top_calls})")
    if paid:
        parts = []
        for (model, provider), acc in sorted(paid.items()):
            tariff = lookup_tariff(model, provider, acc["base"])
            src = tariff.get("version") or "yerel tarife bulunamadı"
            flag = " ⚠ maliyet verisi eksik" if acc["cost"] == 0.0 else ""
            parts.append(f"{model} [{provider}] {acc['calls']} çağrı ${acc['cost']:.4f} "
                         f"(tarife: {src}){flag}")
        details.append("Ücretli: " + "; ".join(parts))
    if unknown_status:
        details.append(f"⚠ veri eksikliği: cost_status unknown/NULL {unknown_status} satır")

    return [head, "  " + " | ".join(details)] if details else [head]


def main():
    ap = argparse.ArgumentParser(
        description="Gerçek state.db kullanımından kısa UTC+7 günlük/haftalık/aylık maliyet raporu."
    )
    ap.add_argument("--db", default=DEFAULT_DB, help=f"state.db yolu (varsayılan: {DEFAULT_DB})")
    args = ap.parse_args()

    now = dt.datetime.now(TZ7)
    today = now.date()
    monday = today - dt.timedelta(days=today.weekday())
    sunday = monday + dt.timedelta(days=6)
    day_start = now - dt.timedelta(hours=24)
    month_start = dt.date(today.year, today.month, 1)

    print(f"📊 Maliyet Raporu — Bugün {today.strftime('%d.%m.%Y')} (UTC+7)")
    con, err = open_db(args.db)
    if con is None:
        print(f"⚠️ {err}")
        print("Tarife kaynağı (yerel): " + "; ".join(PRICE_SOURCES) + ".")
        return 1
    try:
        rows = fetch_rows(con)
    finally:
        con.close()

    def in_range(row, start, end):
        ts = row["last_seen"]
        return ts is not None and start <= float(ts) <= end

    daily = [r for r in rows if in_range(r, day_start.timestamp(), now.timestamp())]
    week_s = dt.datetime.combine(monday, dt.time.min, TZ7).timestamp()
    week_e = dt.datetime.combine(sunday, dt.time.max, TZ7).timestamp()
    weekly = [r for r in rows if in_range(r, week_s, week_e)]
    month_s = dt.datetime.combine(month_start, dt.time.min, TZ7).timestamp()
    monthly = [r for r in rows if in_range(r, month_s, now.timestamp())]

    if monday.month == sunday.month:
        week_label = f"{monday.day} {TR_MONTHS[monday.month - 1]} – {fmt_turkish_date(sunday)}"
    else:
        week_label = f"{fmt_turkish_date(monday)} – {fmt_turkish_date(sunday)}"

    sections = (
        (f"GÜNLÜK (son 24 saat, {fmt_tz(day_start.timestamp())}–{fmt_tz(now.timestamp())})", daily),
        (f"HAFTALIK ({today.isocalendar()[1]}. hafta, {week_label})", weekly),
        (f"AYLIK ({TR_MONTHS[today.month - 1]}-{today.year})", monthly),
    )
    for title, section_rows in sections:
        for line in render_section(title, section_rows):
            print(line)

    print("")
    print("Tarife kaynağı (yerel): " + "; ".join(PRICE_SOURCES) + ".")
    print("Not: birim fiyat uydurulmaz; ücretsiz kota kanalları ücretli hesaba dahil edilmez.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
