#!/usr/bin/env python3
import os, tarfile, datetime, sys
vault = "/opt/data/Alfredx"
backup_dir = "/opt/data/backups"
os.makedirs(backup_dir, exist_ok=True)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
out = os.path.join(backup_dir, f"vault_backup_{ts}.tar.gz")
try:
    with tarfile.open(out, "w:gz") as tar:
        tar.add(vault, arcname="Alfredx", recursive=True,
                filter=lambda ti: None if "/.git/" in ti.name or ti.name.endswith("/.git") else ti)
    size = os.path.getsize(out)
    print(f"Backup created: {out} ({size} bytes)")
except Exception as e:
    print(f"Backup FAILED: {e}")
    sys.exit(1)
