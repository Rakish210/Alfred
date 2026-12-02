# Skill storage and the vault boundary

Use when asked why skills live outside the vault, what else lives outside `/opt/data/Alfredx`, or how to move source material into the vault without breaking Hermes.

## Current topology

- `HERMES_HOME=/opt/data`. Hermes' primary skill directory is profile-local: `/opt/data/skills/<category>/<name>/SKILL.md`. `skill_manage` writes new skills there (or to `skills.create_dir` when configured) and edits existing skills where they already live.
- `config.yaml` sets `skills.create_dir: /opt/data/Alfredx/skills`, so new skills are written into the vault, while the profile-local `/opt/data/skills` remains a discovery tier. Keep that directory free of real skills — any copy left there shadows the vault copy. `profiles/` does not exist — only the default profile is in play.
- The vault `/opt/data/Alfredx` is a private git repo and the user's single source of truth. Hermes does not treat it as its home.
- Skill discovery precedence: project-local → local profile → `create_dir` → `external_dirs`. A local copy left in place will shadow a vault copy.

## Decision table

| Material | Examples | Destination |
|---|---|---|
| Source / rules / workflow | `skills/` source files, `scripts/`, `model_router.py`, `agents_list.md`, `KURALLAR.md`, `ceviri/terminoloji.yaml`, docs | Vault, git-tracked |
| Cron job definitions | `cron/jobs.json` | **Keep outside.** Store path is fixed (see "Cron store"); publish a git-tracked copy under the vault instead |
| Secrets | `.env`, `auth.json`, `.ssh/`, tokens | Never vault; `.env` stays source of truth; vault `.gitignore` already blocks `.env*` and key files |
| Runtime / session | `state.db` + WAL, `sessions/`, `cron/*.db`, `cron/output/`, logs, plugins, memories | Outside; active writes cause git conflicts and can leak session data |
| Cache / derived | `cache/`, `.curator_backups/`, `models_dev_cache.json`, `rag_index.pkl` | Outside; regenerable, keep gitignored |
| Installed / machine-specific | `node_modules/`, `pw-browsers/`, `lsp/`, `pets/`, `home/.config/` | Outside; large, binary, machine-specific |
| Temporary content | `attachments/` | Outside; permanent documents belong in `Alfredx/Belgeler/` |

## Category labels and discovery quirks

- **Category headings come from `DESCRIPTION.md`.** Hermes reads `<skills-root>/<category>/DESCRIPTION.md` frontmatter `description` and prints it as the category label; without the file the heading renders bare. Format:
  ```
  ---
  description: <one line>
  ---
  ```
  Quote the value when it contains `: ` — an unquoted colon-space makes the YAML invalid and the label silently disappears.
- **`skills_list`'s `category` field ignores `create_dir`.** `tools/skills_tool.py::_get_category_from_path()` derives the category only from the profile-local dir and `skills.external_dirs`; skills living solely in `skills.create_dir` (the vault) return `category: null` and `categories: []`. The prompt's Skills block is unaffected — it labels categories from the relative path. A null category column after a vault migration is therefore expected, not data loss; never "fix" it by copying skills back into `/opt/data/skills`.
- **Depth decides the label.** `<category>/<name>/SKILL.md` yields category `<category>`; a root-level `<name>/SKILL.md` yields the skill's own name as its category and is not matched by `_get_category_from_path` at all.
- **`skills_list` hides platform-gated skills.** Frontmatter `platforms: [macos]`, `requires_apps`, `environments: [kanban]` filter rows on a Linux host; the files are still on disk and `skill_view` still loads them. Count files / the KATALOG, not the visible list, before concluding a skill is missing.

## Cron store

- Pinned path: `cron/jobs.py::CRON_DIR = get_hermes_home()/cron`; jobs live in `$HERMES_HOME/cron/jobs.json` with `output/`, `*.db`, locks and heartbeat beside it. There is **no config key** to relocate it — the only escape hatches are in-process (`use_cron_store()`) or re-pointing module constants, which are test/embedder paths, not settings.
- Moving `jobs.json` into the vault stops the scheduler (fixed path). A symlink does not survive: Hermes writes atomically (temp file + rename), which replaces the symlink with a regular file. A plain copy creates two sources and drift.
- For "definitions belong in the vault", export a read-only git-tracked copy (or a snapshot script) and label it as a copy; never make it the live store.

### Snapshot pattern for fixed-path live configs

- Copy only definition fields (id, name, prompt, schedule, enabled, delivery, model, skill bindings); strip runtime state (last/next run, status, errors, counters, DB paths, completed counts). Runtime fields churn on every execution and create empty git diffs.
- Write to a fixed vault path with idempotency: compare generated text to the on-disk file and skip writing when identical. Use `tempfile.NamedTemporaryFile(dir=target.parent)` + `os.replace` for atomic writes.
- Scan generated text for secret-like tokens (`api_key`, `token`, `password`, `bearer`, key headers) and abort without writing if found. Never modify, move or symlink the live file; do not schedule the snapshot script without separate approval.
- Reusable implementation: `scripts/cron_jobs_snapshot.py` in the vault.

## Safe skill migration procedure

1. Make the vault the git-tracked source: `hermes config set skills.create_dir /opt/data/Alfredx/skills` (use the config command, not hand-editing `config.yaml`). `hermes config set` expects a YAML list literal for list settings — write `hermes config set skills.external_dirs '[/opt/data/Alfredx/skills]'`; a bare path is rejected as "list expected" and writes nothing. `create_dir` alone leaves `skills_list` categories null; set `external_dirs` to the same vault directory and move root-level skills under category directories to get full category coverage.
2. Move the existing skill tree into that directory, then **empty `/opt/data/skills`** — otherwise the higher-priority local copy shadows the vault copy and drift returns. The old directory keeps runtime state (`.bundled_manifest`, `.curator_state`, `.usage.json`, `.locks/`); remove the now-empty category subdirectories with `rmdir` (self-guarding — it fails on a non-empty dir) and leave the dotfiles alone.
3. Migrate ONE skill first; confirm with `skills_list` / `skill_view` that Hermes discovers it from the new path, then move the rest.
4. Re-check after bundled sync, hub installs and curator activity: those may recreate profile-local skills and restore the shadowing.
5. Symlink is an untested alternative (`skill_manage` write behaviour through a symlink and git symlink handling must be verified before relying on it). Plain copy is rejected: two sources plus shadowing. `Alfredx/.hermes/skills` / `.agents/skills` are project-local paths, only discovered in sessions opened inside that repo.
6. Never put API keys/tokens inside skill content, even though `.gitignore` blocks key files.

## Read-only inventory recipe

Use Python `os.walk` / `glob` rather than shell `find -xdev` (mounts are skipped). For remote URL checks, mask credentials before printing, e.g. pipe `git remote get-url origin` through `re.sub(r'://[^@/]*@','://***@', ...)`. Verify child-reported counts with your own command before repeating them.
