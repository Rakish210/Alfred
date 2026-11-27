---
name: storage-cleanup
description: "Use when auditing or freeing disk space on container/VPS."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [cleanup, disk, storage, vps, container, maintenance]
---

# Storage Cleanup

Procedure for finding and safely freeing disk usage across the Hermes agent container and the VPS host it runs on. Complements `script-inventory-audit` (which owns script-level audits) with system-level sweeps: caches, logs, /tmp, packages, mounts.

## When to use

- The user asks to clean up disk, free space, remove old caches/files/scripts.
- After retiring a project, before backups, or during periodic maintenance.
- A disk-full or growing-usage signal appears in monitoring.

## Always-on gates

1. **Inventory first, delete last.** Enumerate sizes before proposing anything; never delete an item you did not list.
2. **Per-item approval for multi-file/risky deletions.** Present each candidate with evidence (size, purpose, dependents, recoverability) and wait for an explicit yes per item or group. "Silebilirsin" authorizes the search and the proposal, not the deletion (see `alfred-conventions`).
3. **Keep runtime/state intact.** Never touch sockets, lock files, active logs, the vault, `state.db`, or live service data unless the user names them.
4. **Report per environment.** Never merge container numbers with host numbers; say which side each measurement came from.
5. **Log the outcome.** Append the cleanup result to vault `Wiki/log.md` and commit + push so other instances see it.

## Task-cancellation cleanup

When a task is cancelled and the user asks to remove its artifacts, inventory every item created for that task: scratch/extraction directories, probe downloads, task-specific web-cache copies, pip packages installed solely for the task, and task-specific attachments under `/opt/data/attachments/`. Delete only items confirmed created for that task, verify each exact path, confirm `git -C /opt/data/Alfredx status --short` is clean, and report each removal with its size. Explicit authorization to remove the whole set supersedes per-item approval, but the inventory and the verification still happen before and after deletion. Keep the receipt of removed packages so they can be reinstalled.

## Procedure

1. **Inventory both sides.** Container: `du -sh --exclude=.git */ .[!.]*` in `/opt/data`, plus a `find -size +50M` hunt. Host (via SSH): `/tmp`, `/var/cache/apt`, `/opt/data`, `docker system df`, `df -h /`.
2. **Classify every candidate** before proposing: *Safe* (regenerable cache, rotated log stripe, hash-verified duplicate) · *Conditional* (unused package/tool — needs a usage scan) · *Sensitive* (credentials/keys — handle separately, verify the canonical copy) · *Keep* (runtime, vault, active services).
3. **Present a table**: item · size · evidence · proposed action. Wait for approval; do not bundle unrelated items into one approval.
4. **Prefer vendor purge commands over `rm`** for caches (pip/apt/npm/pnpm) — they know their own layout. Recipes: `references/disk-cleanup-commands.md`.
5. **Prove dependencies before removing shared libraries or package stacks** (wrapper script + `ldd` for the SONAME; import grep + `pip show` `Required-by` for packages). Keep the receipt of what was removed.
6. **Delete in small batches**, verify each path exactly, then report freed space and final `df -h` per environment.

## Pitfalls

- **Commit only the log file when the vault tree has unrelated dirty work.** After a cleanup, `git add Wiki/log.md && git commit -m "log: ..." && git push` records the outcome without bundling unrelated uncommitted skills or scripts; a blanket `git add -A` ships work you never reviewed.

- **A named untracked file needs a reference scan before deletion.** An untracked delete leaves no git trace, so grep the vault for its basename/symbol, record its SHA-256, delete the exact path, then verify absence by `[ -e <path> ]` and log the hash — recovery is otherwise impossible.
- **"Önce anlayalım" is a read-only inventory request, not a delete.** For dirty tracked files, list `git status --short`, `git diff --stat` and each `git diff`, explain every change in one line, and stop; do not `git checkout --` or `git add -A` until Şef gives a per-file disposition.

- **Root-owned files inside the container cannot be removed by the `hermes` user** (uid 10000, no sudo in-container). Use the host route: `ssh deploy@<vps> 'sudo -n docker exec <container> rm -rf <path>'`. Do not declare a path undeletable before trying the host.
- **`/tmp` sweeps must preserve runtime items**: `.X11-unix`, `.ICE-unix`, `uv-*.lock`, `scratchpad`, `hermes-runtime`, `lo_out`, `systemd-private-*`. Delete named leftovers only.
- **`apt-get clean` empties `archives/` AND `pkgcache.bin`/`srcpkgcache.bin`** (verify with `apt-get -s clean` first); the index caches regenerate on the next `apt update`, so it is safe.
- **Keep the ACTIVE log** (`agent.log`, `errors.log`, `gui.log`); remove only rotated stripes (`*.log.1`, `*.log.2`), and confirm mtimes before deleting.
- **Removing a shared library breaks the tool that links it.** Read the consumer wrapper (it usually exports `LD_LIBRARY_PATH`) and run `ldd` to learn the exact SONAME (e.g. `libredwg.so.0`); collapse identical-hash siblings down to that name, then run the tool to prove it still starts.
- **Mounted data is invisible to `find / -xdev`** — a container-wide sweep silently skips `/opt/data`, where the bulk usually lives. Scan mounted paths explicitly.
- **Empty parent directories are a separate decision.** Report them; do not silently `rmdir` the parent after its last child is gone.

## Support files

- `references/disk-cleanup-commands.md` — verified command recipes (caches, logs, root-owned removal, verification, preserve list).

## Related skills

- `script-inventory-audit` — script-level audit and archive-over-delete disposal.
- `alfred-conventions` — standing rules, including the per-item deletion gate.
- `vps-docker-stacks` — compose stack inspection on the host.
- `hermes-agent` — Hermes config/session/cron operations.
