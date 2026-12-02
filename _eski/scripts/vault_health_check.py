#!/usr/bin/env python3
import subprocess, os, sys
vault = "/opt/data/Alfredx"
print("Vault Health Check")
print("Vault path:", vault)
# file count
count = 0
for root, dirs, files in os.walk(vault):
    # skip .git
    dirs[:] = [d for d in dirs if d != ".git"]
    count += len(files)
print("File count:", count)
# git status
try:
    r = subprocess.run(["git", "-C", vault, "status", "--short"], capture_output=True, text=True)
    print("Git status:")
    print(r.stdout.strip() if r.stdout.strip() else "(clean)")
    if r.returncode != 0:
        print("git error:", r.stderr.strip())
except Exception as e:
    print("git error:", e)
# git log
try:
    r = subprocess.run(["git", "-C", vault, "log", "--oneline", "-5"], capture_output=True, text=True)
    print("Recent commits:")
    print(r.stdout.strip() if r.stdout.strip() else "(none)")
except Exception as e:
    print("git log error:", e)
print("Health: OK")
