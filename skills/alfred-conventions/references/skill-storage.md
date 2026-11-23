# Skill storage and the vault boundary

Use when asked why skills live outside the vault, what else lives outside `/opt/data/Alfredx`, or how to move source material into the vault without breaking Hermes.

## Current topology

- `HERMES_HOME=/opt/data`. Hermes' primary skill directory is profile-local: `/opt/data/skills/<category>/<name>/SKILL.md`. `skill_manage` writes new skills there (or to `skills.create_dir` when configured) and edits existing skills where they already live.
- `config.yaml` has no `skills:` section in this install, so `create_dir`/`external_dirs` are unset and the default runtime directory applies. `profiles/` does not exist — only the default profile is in play; profile isolation cannot be verified from this install.
- The vault `/opt/data/Alfredx` is a private git repo and the user's single source of truth. Hermes does not treat it as its home.
- Skill discovery precedence: project-local → local profile → `create_dir` → `external_dirs`. A local copy left in place will shadow a vault copy.

## Decision table

| Material | Examples | Destination |
|---|---|---|
| Source / rules / workflow | `skills/` source files, `scripts/`, `model_router.py`, `agents_list.md`, `KURALLAR.md`, `ceviri/terminoloji.yaml`, `cron/jobs.json` definitions, docs | Vault, git-tracked |
| Secrets | `.env`, `auth.json`, `.ssh/`, tokens | Never vault; `.env` stays source of truth; vault `.gitignore` already blocks `.env*` and key files |
| Runtime / session | `state.db` + WAL, `sessions/`, `cron/*.db`, `cron/output/`, logs, plugins, memories | Outside; active writes cause git conflicts and can leak session data |
| Cache / derived | `cache/`, `.curator_backups/`, `models_dev_cache.json`, `rag_index.pkl` | Outside; regenerable, keep gitignored |
| Installed / machine-specific | `node_modules/`, `pw-browsers/`, `lsp/`, `pets/`, `home/.config/` | Outside; large, binary, machine-specific |
| Temporary content | `attachments/` | Outside; permanent documents belong in `Alfredx/Belgeler/` |

## Safe skill migration procedure

1. Make the vault the git-tracked source: `hermes config set skills.create_dir /opt/data/Alfredx/skills` (use the config command, not hand-editing `config.yaml`).
2. Move the existing skill tree into that directory, then **empty `/opt/data/skills`** — otherwise the higher-priority local copy shadows the vault copy and drift returns.
3. Migrate ONE skill first; confirm with `skills_list` / `skill_view` that Hermes discovers it from the new path, then move the rest.
4. Re-check after bundled sync, hub installs and curator activity: those may recreate profile-local skills and restore the shadowing.
5. Symlink is an untested alternative (`skill_manage` write behaviour through a symlink and git symlink handling must be verified before relying on it). Plain copy is rejected: two sources plus shadowing. `Alfredx/.hermes/skills` / `.agents/skills` are project-local paths, only discovered in sessions opened inside that repo.
6. Never put API keys/tokens inside skill content, even though `.gitignore` blocks key files.

## Read-only inventory recipe

Use Python `os.walk` / `glob` rather than shell `find -xdev` (mounts are skipped). For remote URL checks, mask credentials before printing, e.g. pipe `git remote get-url origin` through `re.sub(r'://[^@/]*@','://***@', ...)`. Verify child-reported counts with your own command before repeating them.
