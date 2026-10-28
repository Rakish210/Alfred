#!/usr/bin/env python3
# Minimal cost tracker: reads token usage from state.db if available, else placeholder
import os, sqlite3, datetime
db = "/opt/data/state.db"
total_tokens = 0
if os.path.exists(db):
    try:
        con = sqlite3.connect(db)
        cur = con.cursor()
        # best-effort: look for any table with token columns
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for t in tables:
            cols = [c[1] for c in cur.execute(f"PRAGMA table_info({t})").fetchall()]
            if "tokens" in cols or "token_count" in cols or "total_tokens" in cols:
                col = "tokens" if "tokens" in cols else ("token_count" if "token_count" in cols else "total_tokens")
                try:
                    total_tokens += cur.execute(f"SELECT COALESCE(SUM({col}),0) FROM {t}").fetchone()[0] or 0
                except Exception:
                    pass
        con.close()
    except Exception as e:
        print("db read error:", e)
cost = total_tokens / 1_000_000 * 3.0  # rough estimate $3/1M tokens
print(f"Toplam token: {total_tokens}")
print(f"Tahmini maliyet: ${cost:.4f}")
print(f"Tarih: {datetime.date.today()}")
