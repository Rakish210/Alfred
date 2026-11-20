#!/usr/bin/env python3
"""Maliyet raporu: state.db icindeki GERCEK kullanım satırlarından, UTC+7 bazında.

Kurallar:
  * Uydurma / yansıtıcı birim fiyat YOK (eski sabit birim fiyat fallback'i kaldirildi).
  * Maliyet once actual_cost_usd, yoksa estimated_cost_usd; ikisi de 0 ve tum
    modeller *:free ise "$0.0000 (ücretsiz modeller)".
  * Ucretli model varsa model/provider/token/maliyet ayri satırda; gercek
    tarife yalnızca yerel Hermes kaynaklarından okunur, bulunamazsa
    "tarife bilgisi yerel kaynakta yok" denir. Birim fiyat uydurulmaz.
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

# Yerel fiyat tablosunu SURETLE dogrudan okuyan, ag I/O yapmayan probe.
# usage_pricing modulunu dis python'dan (venv) içe aktarir: cozumdeki sistem
# python'larinda ruamel.yaml eksik oldugu icin venv kullanilir.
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
if entry is None:
    print(json.dumps({"found": False}))
else:
    print(json.dumps({
        "found": True,
        "input": str(entry.input_cost_per_million),
        "output": str(entry.output_cost_per_million),
        "cache_read": None if entry.cache_read_cost_per_million is None else str(entry.cache_read_cost_per_million),
        "cache_write": None if entry.cache_write_cost_per_million is None else str(entry.cache_write_cost_per_million),
        "version": entry.pricing_version or "",
        "url": entry.source_url or "",
        "source": entry.source or "",
        "route_provider": route.provider,
        "billing_mode": route.billing_mode,
    }))
'''

_tariff_cache = {}


def lookup_tariff(model, provider, base_url):
    """Yerel Hermes fiyat tablosundan GERCEK birim fiyat; bulunamazsa found=False.

    Hicbir durumda tahmini birim fiyat uretilmez."""
    key = (model or "", provider or "", base_url or "")
    if key in _tariff_cache:
        return _tariff_cache[key]
    result = {"found": False}
    candidates = [VENV_PY, sys.executable]
    seen = set()
    for py in candidates:
        if not py or py in seen or not os.path.exists(py):
            continue
        seen.add(py)
        try:
            proc = subprocess.run(
                [py, "-c", _PRICE_PROBE, key[0], key[1], key[2]],
                capture_output=True, text=True, timeout=20,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                result = json.loads(proc.stdout.strip().splitlines()[-1])
                if result.get("found"):
                    break
        except Exception as exc:  # yerel kaynak okunamadi -> bilinmiyor
            result = {"found": False, "error": str(exc)}
    _tariff_cache[key] = result
    return result


def tariff_text(tariff):
    if not tariff.get("found"):
        return "Tarife bilgisi yerel kaynakta yok (yerel Hermes fiyat tablolarında eşleşme bulunamadı)."
    parts = []
    for label, key in (("girdi", "input"), ("çıktı", "output"),
                       ("cache-okuma", "cache_read"), ("cache-yazma", "cache_write")):
        if tariff.get(key) is not None:
            parts.append(f"{label} ${tariff[key]}/1M")
    ver = tariff.get("version") or tariff.get("source") or "?"
    return ("Tarife (yerel kaynak): " + ", ".join(parts)
            + f" — kaynak: /opt/hermes/agent/usage_pricing.py::_OFFICIAL_DOCS_PRICING ({tariff.get('source', 'official_docs_snapshot')}, {ver})")


def is_free(model):
    return (model or "").strip().lower().endswith(":free")


def row_cost(row):
    """Once actual_cost_usd, yoksa estimated_cost_usd. Ikisi de 0/None -> 0."""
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
    cur = con.cursor()
    if not con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_model_usage'"
    ).fetchone():
        return []
    return list(cur.execute(
        "SELECT model, billing_provider, billing_base_url, api_call_count, "
        "input_tokens, output_tokens, reasoning_tokens, cache_read_tokens, cache_write_tokens, "
        "actual_cost_usd, estimated_cost_usd, cost_status, cost_source, last_seen "
        "FROM session_model_usage"
    ).fetchall())


def render_section(title, window_text, rows):
    lines = ["", f"=== {title} ===", f"Pencere: {window_text}"]
    if not rows:
        lines += ["Kayıt: 0 satır", "Token: girdi 0 | çıktı 0 | reasoning 0 | cache: okuma 0, yazma 0",
                  "Maliyet: $0.0000 (ücretsiz modeller)", "Ücretli model: yok",
                  "Veri eksikliği: cost_status NULL/unknown: 0 satır — sorun yok."]
        return lines

    tin = tout = treason = tcache_r = tcache_w = 0
    calls = 0
    total_cost = 0.0
    paid = {}          # (model, provider) -> aggregated
    unknown_status = 0
    paid_zero_cost = 0

    for row in rows:
        tin += row["input_tokens"] or 0
        tout += row["output_tokens"] or 0
        treason += row["reasoning_tokens"] or 0
        tcache_r += row["cache_read_tokens"] or 0
        tcache_w += row["cache_write_tokens"] or 0
        calls += row["api_call_count"] or 0
        status = (row["cost_status"] or "").strip().lower()
        if status in ("", "null", "unknown"):
            unknown_status += 1
        cost, source_field = row_cost(row)
        total_cost += cost
        if not is_free(row["model"]):
            k = (row["model"], row["billing_provider"] or "-")
            acc = paid.setdefault(k, {"tokens": [0, 0, 0, 0, 0], "cost": 0.0,
                                      "source": None, "base": row["billing_base_url"] or ""})
            acc["tokens"][0] += row["input_tokens"] or 0
            acc["tokens"][1] += row["output_tokens"] or 0
            acc["tokens"][2] += row["reasoning_tokens"] or 0
            acc["tokens"][3] += row["cache_read_tokens"] or 0
            acc["tokens"][4] += row["cache_write_tokens"] or 0
            acc["cost"] += cost
            if source_field:
                acc["source"] = source_field
            if cost == 0.0:
                paid_zero_cost += 1

    lines.append(f"Kayıt: {len(rows)} satır | API çağrısı: {calls}")
    lines.append(
        f"Token: girdi {fmt_tokens(tin)} | çıktı {fmt_tokens(tout)} | "
        f"reasoning {fmt_tokens(treason)} | cache: okuma {fmt_tokens(tcache_r)}, yazma {fmt_tokens(tcache_w)}"
    )
    if paid:
        lines.append(f"Maliyet: ${total_cost:.4f}")
        lines.append(f"Ücretli modeller ({len(paid)}):")
        for (model, provider), acc in sorted(paid.items()):
            lines.append(f"  • {model} [provider: {provider}]")
            i, o, r, cr, cw = acc["tokens"]
            lines.append(f"    Token: girdi {fmt_tokens(i)} | çıktı {fmt_tokens(o)} | reasoning {fmt_tokens(r)} | cache: okuma {fmt_tokens(cr)}, yazma {fmt_tokens(cw)}")
            src = acc["source"] or "maliyet alanı 0"
            lines.append(f"    Maliyet: ${acc['cost']:.4f} ({src})")
            lines.append("    " + tariff_text(lookup_tariff(model, provider, acc["base"])))
    elif total_cost == 0.0:
        lines.append("Maliyet: $0.0000 (ücretsiz modeller)")
        lines.append("Ücretli model: yok")
    else:
        lines.append(f"Maliyet: ${total_cost:.4f}")
        lines.append("Ücretli model: yok")

    if unknown_status:
        lines.append(f"Veri eksikliği: cost_status NULL/unknown: {unknown_status} satır — ⚠️ maliyet verisi eksik.")
    else:
        lines.append("Veri eksikliği: cost_status NULL/unknown: 0 satır — sorun yok.")
    if paid_zero_cost:
        lines.append(f"⚠️ maliyet verisi eksik: {paid_zero_cost} ücretli satırda maliyet alanı 0/None.")
    return lines


def main():
    ap = argparse.ArgumentParser(
        description="Gerçek state.db kullanımından UTC+7 günlük/haftalık/aylık maliyet raporu üretir."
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
    print(f"Saat dilimi: UTC+7 (Kazakistan) | gün/hafta/ay sınırları UTC+7 bazında | DB: {args.db} (salt okunur)")

    con, err = open_db(args.db)
    if con is None:
        print(f"⚠️ {err}")
        print("Tarife kaynağı (yerel, yalnızca gerçek veri varsa kullanılır): "
              + "; ".join(PRICE_SOURCES) + ".")
        return 1
    try:
        rows = fetch_rows(con)
    finally:
        con.close()

    def in_range(row, start, end):
        ts = row["last_seen"]
        if ts is None:
            return False
        return start <= float(ts) <= end

    daily = [r for r in rows if in_range(r, day_start.timestamp(), now.timestamp())]
    week_s = dt.datetime.combine(monday, dt.time.min, TZ7).timestamp()
    week_e = dt.datetime.combine(sunday, dt.time.max, TZ7).timestamp()
    weekly = [r for r in rows if in_range(r, week_s, week_e)]
    month_s = dt.datetime.combine(month_start, dt.time.min, TZ7).timestamp()
    monthly = [r for r in rows if in_range(r, month_s, now.timestamp())]

    for line in render_section(
        "GÜNLÜK (son 24 saat, UTC+7)",
        f"{fmt_tz(day_start.timestamp())} – {fmt_tz(now.timestamp())} (UTC+7)", daily,
    ):
        print(line)

    if monday.month == sunday.month:
        week_label = f"{monday.day} {TR_MONTHS[monday.month - 1]} – {fmt_turkish_date(sunday)}"
    else:
        week_label = f"{fmt_turkish_date(monday)} – {fmt_turkish_date(sunday)}"
    for line in render_section(
        f"HAFTALIK — {today.isocalendar()[1]}. hafta ({week_label})",
        f"{monday.strftime('%d.%m.%Y')} 00:00 – {sunday.strftime('%d.%m.%Y')} 23:59 (UTC+7, ISO hafta)",
        weekly,
    ):
        print(line)

    for line in render_section(
        f"AYLIK — {TR_MONTHS[today.month - 1]}-{today.year}",
        f"{month_start.strftime('%d.%m.%Y')} 00:00 – {fmt_tz(now.timestamp())} (UTC+7, ay başından bugüne)",
        monthly,
    ):
        print(line)

    print("")
    print("Tarife kaynağı (yerel): " + "; ".join(PRICE_SOURCES) + ".")
    print("Not: birim fiyat uydurulmaz; eşleşme yoksa 'tarife bilgisi yerel kaynakta yok' yazılır.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
