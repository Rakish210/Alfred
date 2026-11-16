#!/usr/bin/env python3
# Cost tracker: token + maliyet verisi state.db icindeki gercek kullanım tablolarından okunur.
# Oncelik: session_model_usage (model bazli, estimated_cost_usd dolu). Yoksa sessions.
import os, sqlite3, datetime

db = "/opt/data/state.db"

total_in = total_out = total_reason = total_cache = 0
cost = 0.0

if os.path.exists(db):
    try:
        con = sqlite3.connect(db)
        cur = con.cursor()

        def has_table(name):
            return cur.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None

        if has_table("session_model_usage"):
            total_in, total_out, total_reason, total_cache = cur.execute(
                "SELECT COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0), "
                "COALESCE(SUM(reasoning_tokens),0), COALESCE(SUM(cache_read_tokens),0) "
                "FROM session_model_usage"
            ).fetchone()
            cost = cur.execute(
                "SELECT COALESCE(SUM(estimated_cost_usd),0) FROM session_model_usage"
            ).fetchone()[0] or 0.0

        # fallback / bozuk usage tablosu: sessions
        if (total_in + total_out) == 0 and has_table("sessions"):
            total_in, total_out, total_reason = cur.execute(
                "SELECT COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0), "
                "COALESCE(SUM(reasoning_tokens),0) FROM sessions"
            ).fetchone()
            cost = cur.execute(
                "SELECT COALESCE(SUM(estimated_cost_usd),0) FROM sessions"
            ).fetchone()[0] or 0.0

        con.close()
    except Exception as e:
        print("db read error:", e)

# Faturalanan token = giris + cikis + reasoning (cache okuma ayri, dusuk tarifeli)
total_tokens = total_in + total_out + total_reason

# Tahmini maliyet yoksa yaklasik tarife: $3 / 1M token
if cost == 0.0:
    cost = total_tokens / 1_000_000 * 3.0

print(f"Toplam token: {total_tokens}")
print(f"Tahmini maliyet: ${cost:.4f}")
print(f"Cache okuma: {total_cache}")
print(f"Tarih: {datetime.date.today()}")
