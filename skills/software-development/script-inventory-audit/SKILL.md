---
name: script-inventory-audit
description: "Audit scripts and system artifacts: status, deps, disposal."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [scripts, audit, inventory, vault, dependencies, destructive-scripts]
---

# Script Inventory Audit

Catalogues every script under a root (default `/opt/data/Alfredx/scripts/` plus the scratch dirs), reporting status and purpose so the owner can decide what to keep, archive, or delete. Run this instead of hand-writing per-file summaries.

## When to use
- The user asks "how many scripts are there / what do they do / what state are they in".
- Deciding which scratch scripts belong in the permanent, git-synced `Alfredx/scripts/` directory.
- Before a cleanup, migration, or backup pass over the vault.
- For non-script storage sweeps (package caches, rotated logs, `/tmp`, host disk), see the `storage-cleanup` skill.

## Where things live (user convention)

| Kind | Path |
|---|---|
| Permanent, shared (vault, git-synced) | `/opt/data/Alfredx/scripts/*.py` |
| Temporary / test / one-off | `/opt/data/scratch/*.py`, `/opt/data/attachments/*.py` |
| Rules | Only files under `Alfredx/scripts/` count as "the scripts"; scratch is transient by convention |

## Procedure

1. **Enumerate both roots** and capture size + mtime: `ls -la --time-style=long-iso <dir>`.
2. **Check version control**: `git -C /opt/data/Alfredx status --short scripts/` — a clean tree means nothing pending; dirty output means uncommitted work to mention.
3. **Run the audit script**: `python3 scripts/audit_scripts.py /opt/data/Alfredx/scripts` (see `scripts/audit_scripts.py`). It prints, per script: byte size, mtime, compile status, docstring first line (purpose), third-party imports, and executable bit.
4. **Read the head of each script** (`head -40`) for the ones whose purpose the docstring doesn't state — purpose lives in module constants, CLI args, and recipient lists.
5. **Verify runtime readiness**: check that each third-party import resolves (`importlib.util.find_spec`) and that referenced env keys exist *by name only* (never print values). Key file: `/opt/data/.env`.
6. **Verify referenced artifacts exist**: output dirs/files the scripts consume or produce (e.g. `/opt/data/Mekanik Birim Fiyat`, `/opt/data/backups`, `/opt/data/Alfredx/rag_index.pkl`, `/opt/data/node_modules/.bin/agentmail`).
7. **Flag destructive scripts explicitly** — anything that deletes data, forwards mail, or sends to real recipients. Do not soften; name what it destroys.
8. **Report as a table** (Script · Status · Purpose), then a short "attention" section for destructive scripts, stale artifacts, and scratch files that are candidates to move into `Alfredx/scripts/`.

## Disposal workflow (removing or archiving scripts)

Run this when the audit turns into "delete these". Destruction is irreversible for untracked files, so make every candidate reversible before removing it.

1. **Bucket the candidates with evidence** (the user decides per bucket):
   - *Safe to delete* — one-off scripts whose output already exists on disk and whose input is regenerable (data hardcoded in the script, or the source JSON/PDF still present).
   - *Move or archive first* — unique products/tools other workflows depend on, or files still referenced by a remaining script.
   - *Inspect first* — anything holding credentials, connection details, or root/sudo access. Show the contents; let the user choose.
2. **Make the deletion reversible BEFORE deleting:**
   - Tracked file → already recoverable with `git show HEAD:<path>`; say so.
   - Untracked file → copy it into the git-synced `Alfredx/scripts/` under a `_legacy`/`archive` name and confirm `sha256sum` matches source and copy, THEN remove the original. An untracked deletion leaves no trace in `git status`, so git cannot prove afterwards what existed.
3. **Check helper dependencies:** if a script reads an intermediate dump (extracted page text, payload JSON), confirm the upstream PDF/JSON is still present so the data can be regenerated — or keep the pair together.
4. **Delete, then verify by exact path** (`[ -e "$f" ] && echo "HALA VAR" || echo "silindi"`) rather than trusting `rm`'s exit status.
5. **Leftover empty directories are a separate decision** — ask, don't silently remove.

Default to archive-over-delete whenever a file is untracked and not provably redundant.

## Output shape the user expects

- One table of all permanent scripts, status column from the audit (compiles / syntax error / missing dep).
- Separate line for scratch scripts (count + names), not mixed into the permanent table.
- A short bullet list of risks/stale items. No long prose, no narration of the commands run.

## Pitfalls

- **Never print `.env` values.** Presence-only check: split on `=` and report key names. Printing a secret is an irreversible leak.
- **A clean `git status` does not mean scripts are current** — it only means committed. Check mtimes against artifact dates (e.g. a monthly PDF produced later than the parser's last edit means the pipeline hasn't run since).
- **`rag_query.py`-style scripts point at `VAULT/rag_index.pkl`** — confirm the pickle exists and note its age; a missing index means the query path silently returns nothing rather than erroring.
- **Scripts read `/opt/data/.env` directly with a naive split on `KEY=`** — if the key is commented out or absent, they raise `IndexError`/`KeyError`. Report missing keys as the likely cause of a silent failure.
- **`clean_inbox.py` deletes every message in the inbox in a loop.** Say plainly that it is irreversible and must never be run speculatively.
- **Do not collapse scratch into the permanent set.** Scratch files are transient by the user's own convention; mixing them makes the audit noisy and the vault dirty.
- **Untracked files vanish without a git trace.** `git status` stays clean after deleting an untracked file, so there is no built-in undo — a hash-verified archive copy is the only safety net.
- **Editable pip installs dangle when their source dir is deleted.** Check `*.dist-info/direct_url.json` and `__editable__*.pth` for paths that no longer exist, and uninstall them during cleanup (`python3 -m pip uninstall <pkg>` when the active venv has no pip module).
- **Before uninstalling a large package stack (GUI toolkits, browser binaries), prove it is an orphan:** grep `skills/`, `scripts/`, `bin/`, and cron prompts for the module name, and confirm `pip show <pkg>` reports an empty `Required-by`. A package with no dependents and no imports is leftovers from a retired project. Keep the receipt (which packages you removed) so it can be reinstalled if a future task needs it.
- **Deduplicating shared libraries:** read the consumer's wrapper (it usually exports `LD_LIBRARY_PATH`) and run `ldd` on the binary to learn the exact SONAME the loader resolves (e.g. `libredwg.so.0`). Collapse same-size, identical-`sha256sum` siblings down to that one name, then run the tool to prove it still starts — removing the SONAME the loader wants leaves the tool unable to launch.
- **An emptied repo is usually a deliberate retirement, not lost data.** Read the last few commits before reporting a working tree as "missing everything" — a run of "clear repository contents / remove final file / empty repository" commits means the owner wiped it on purpose.
