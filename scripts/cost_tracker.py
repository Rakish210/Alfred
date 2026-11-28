#!/usr/bin/env python3
"""Kısa maliyet raporu: 1 başlık + günlük/haftalık/aylık birer satır. UTC+7.

Kurallar:
  * Uydurma birim fiyat YOK. Maliyet yalnızca DB'deki actual/estimated alanlardan.
  * ":free" modeller ve Şef onaylı ücretsiz-kota kanalları ücretli hesaba girmez.
  * Google AI Studio kotası kanıtı: 28.11.2026 Şef bildirimi + errors.log'ta
    GOOGLE_API_KEY için generate_content_free_tier_requests 429 (kota doldu).
    Faturalandırma açılırsa FREE_TIER_LANES'ten kaldır; actual_cost_usd>0
    olan satır zaten otomatik ücretli sayılır.
  * DB her zaman salt-okunur (mode=ro).
"""
import argparse
import datetime as dt
import os
import sqlite3
import sys

DEFAULT_DB = "/opt/data/state.db"
TZ7 = dt.timezone(dt.timedelta(hours=7))
FREE_TIER_LANES = (
    ("gemini", "generativelanguage.googleapis.com", "Gemini"),
)


def fmt_compact(n):
    n = int(n or 0)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".replace(".", ",") + "M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(n)


def fmt_cost(c):
    c = float(c or 0)
    if c == 0 or c >= 0.01:
        return f"${c:.2f}"
    return f"${c:.4f}"


def is_free(model):
    return (model or "").strip().lower().endswith(":free")


def free_tier_lane(row):
    try:
        if float(row["actual_cost_usd"] or 0) > 0:
            return None
    except (TypeError, ValueError):
        pass
    provider = (row["billing_provider"] or "").strip().lower()
    base = (row["billing_base_url"] or "").strip().lower()
    for lane_provider, lane_base, label in FREE_TIER_LANES:
        if provider == lane_provider and lane_base in base:
            return label
    return None


def row_cost(row):
    for field in ("actual_cost_usd", "estimated_cost_usd"):
        val = row[field]
        if val is None:
            continue
        try:
            num = float(val)
        except (TypeError, ValueError):
            continue
        if num != 0.0:
            return num
    return 0.0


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
    return list(con.execute(
        "SELECT model, billing_provider, billing_base_url, api_call_count, "
        "input_tokens, output_tokens, actual_cost_usd, estimated_cost_usd, "
        "cost_status, last_seen FROM session_model_usage"
    ).fetchall())


def render_line(title, rows):
    calls = tin = tout = 0
    paid_cost = 0.0
    paid_zero = 0
    missing_status = 0
    free_calls = 0
    lanes = {}

    for row in rows:
        c = row["api_call_count"] or 0
        calls += c
        tin += row["input_tokens"] or 0
        tout += row["output_tokens"] or 0
        status = (row["cost_status"] or "").strip().lower()
        if status in ("", "null", "unknown"):
            missing_status += 1
        cost = row_cost(row)
        lane = free_tier_lane(row)
        if lane:
            lanes[lane] = lanes.get(lane, 0) + c
            continue
        if is_free(row["model"]):
            free_calls += c
            paid_cost += cost
            continue
        paid_cost += cost
        if cost == 0.0:
            paid_zero += 1

    bits = [f"{calls} çağrı", f"{fmt_compact(tin)}/{fmt_compact(tout)} token",
            f"ücretli {fmt_cost(paid_cost)}"]
    free_bits = [f"{name} {c}" for name, c in sorted(lanes.items())]
    if free_calls:
        free_bits.append(f":free {free_calls}")
    if free_bits:
        bits.append("ücretsiz: " + ", ".join(free_bits))
    warn = []
    if missing_status:
        warn.append(f"{missing_status} satır")
    if paid_zero:
        warn.append(f"{paid_zero} ücretli")
    if warn:
        bits.append("⚠ eksik: " + ", ".join(warn))
    return f"{title}: " + " | ".join(bits)


def main():
    ap = argparse.ArgumentParser(description="Kısa maliyet raporu (UTC+7).")
    ap.add_argument("--db", default=DEFAULT_DB, help=f"state.db yolu (varsayılan: {DEFAULT_DB})")
    args = ap.parse_args()

    now = dt.datetime.now(TZ7)
    today = now.date()
    monday = today - dt.timedelta(days=today.weekday())
    sunday = monday + dt.timedelta(days=6)
    day_start = now - dt.timedelta(hours=24)
    month_start = dt.date(today.year, today.month, 1)

    con, err = open_db(args.db)
    if con is None:
        print(f"📊 Maliyet — {today.strftime('%d.%m.%Y')} (UTC+7)\n⚠️ {err}")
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

    print(f"📊 Maliyet — {today.strftime('%d.%m.%Y')} (UTC+7)")
    print(render_line("Günlük", daily))
    print(render_line(f"Haftalık ({today.isocalendar()[1]}. hafta)", weekly))
    print(render_line("Aylık", monthly))
    return 0


if __name__ == "__main__":
    sys.exit(main())
