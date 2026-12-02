# Troubleshooting

### Voice not working
1. Check `stt.enabled: true` in config.yaml
2. Verify provider: `python -c "import pm; pm.sync_venv(['stt-whisper'], explicit=True)"` or set API key
3. In gateway: `/restart`. In CLI: exit and relaunch.

### Tool not available
1. `hermes tools` — check if toolset is enabled for your platform
2. Some tools need env vars (check `.env`)
3. `/reset` after enabling tools

### Model/provider issues
1. `hermes doctor` — check config and dependencies
2. `hermes auth` — re-authenticate OAuth providers (or `hermes auth add <provider>`)
3. Check `.env` has the right API key
4. **Copilot 403**: `gh auth login` tokens do NOT work for Copilot API. You must use the Copilot-specific OAuth device code flow via `hermes model` → GitHub Copilot.

### Changes not taking effect
- **Tools/skills:** `/reset` starts a new session with updated toolset
- **Config changes:** In gateway: `/restart`. In CLI: exit and relaunch.
- **Code changes:** Restart the CLI or gateway process

### web_extract shows a stale page (result caching)
`web_search`/`web_extract` cache results for 20 minutes (PR #94618) — a
repeat fetch of the same URL within the TTL is served from cache, which
can look like "my website changes aren't showing up."

Automatic carveouts (always fetched live, never cached):
- localhost / 127.0.0.1 / `*.local` / `*.localhost` / single-label LAN
  hostnames / private + link-local IP ranges (dev servers, hot-reload
  builds, chat-GUI artifact previews)
- URLs matched by `security.website_blocklist`
- failed responses and keyless-rescue-served responses

Developing a site tested over the PUBLIC internet (Vercel/Netlify
preview, ngrok/cloudflared tunnel, staging domain)? Public DNS isn't
auto-carved-out — list the host in config.yaml:

```yaml
web:
  cache_exempt_hosts:      # always fetched live; effective immediately
    - mysite.vercel.app
    - "*.ngrok-free.app"
    - mysite.dev           # suffix match: also covers preview.mysite.dev
```

Blunt instruments: `web.cache_ttl_minutes: 1` (min) or
`web.cache_enabled: false` disables both caches entirely.

### Skills not showing
1. `hermes skills list` — verify installed
2. `hermes skills config` — check platform enablement
3. Load explicitly: `hermes -s name` (or the skill's own `/<name>` slash command)

### Session deletion: ID mismatch
`hermes sessions list` can show IDs that are not present in `state.db` (for example
routing/session keys from the gateway index). If `hermes sessions delete <id>`
reports "No session", query the canonical IDs directly:

```bash
python3 -c "import sqlite3; c=sqlite3.connect('$HERMES_HOME/state.db'); [print(r[0]) for r in c.execute('SELECT id FROM sessions')]"
```

Delete using the canonical `state.db` ID. Open (non-ended) sessions are skipped by
`hermes sessions prune`; remove them explicitly with `hermes sessions delete`.

### Git clone into the container (vault / second-brain setup)

- Cloning as `root` into `/opt/data` leaves files `root:root`; the `hermes` user (uid 10000) can read but not write/commit. Fix ownership from the host or via `docker exec -u 0 <container> chown -R hermes:hermes /opt/data/<repo>`.
- Git then reports "dubious ownership" until `git config --global --add safe.directory /opt/data/<repo>`.
- Commit identity is usually unset in the container; set it locally before committing: `git config --local user.name` / `user.email`.
- Private repos: never accept a PAT in chat. Have the user clone with their PAT from their own terminal, or place the token in a file they create themselves; move it into use and delete the file without echoing it.

### Gateway issues
Check logs first:
```bash`
grep -i "failed to send\|error" ~/.hermes/logs/gateway.log | tail -20
```

Common gateway problems:
- **Restarting from inside the gateway process is blocked**: A `hermes gateway restart` invoked from a tool call running inside the gateway is refused — SIGTERM would kill the child before it completes. Run the restart from a separate shell outside the running gateway (host shell, hPanel terminal, or `docker exec`).
- **Containerized installs (s6 supervision)**: If `hermes gateway restart` fails with "no dependency environment is committed for this install", signal the s6 supervisor directly instead: `s6-svc -r /run/service/gateway-default` (binary at `/command/s6-svc`). This restarts the supervised gateway without needing the hermes CLI dependency environment.
- **Config/secret changes need a restart**: Editing `.env` (e.g. adding `TELEGRAM_BOT_TOKEN`) or `config.yaml` does not hot-reload into the running gateway. Restart the gateway process after the edit, then verify the platform appears in `gateway_state.json` platforms.
- **Gateway dies on SSH logout**: Enable linger: `sudo loginctl enable-linger $USER`
- **Gateway dies on WSL2 close**: WSL2 requires `systemd=true` in `/etc/wsl.conf` for systemd services to work. Without it, gateway falls back to `nohup` (dies when session closes).
- **Gateway crash loop**: Reset the failed state: `systemctl --user reset-failed hermes-gateway`

### Adding a persistent background service without root (s6)
If you need a process to survive session ends and auto-restart on crash, and you cannot use systemd/root:
1. Create `/run/service/<name>/run` (executable shell script with `exec`).
2. Run `/command/s6-svscanctl -a /run/service` to tell the running svscan (PID 1) to rescan and start supervising the new service.
3. The service now runs under `s6-supervise` (root) and auto-restarts on crash. It survives session ends but NOT a host/container reboot (because `/run` is tmpfs) — re-run the steps after reboot.
4. `s6-svc` may report "Permission denied" because the supervise dir is root-owned, but the service runs. Do not rely on `s6-svc` for control.

### Platform-specific issues
- **Telegram bot not connecting**: `TELEGRAM_BOT_TOKEN` in `.env` must be an *uncommented* active line (no leading `#`); a commented placeholder is treated as unset. If the user insists they added it but `grep` shows nothing, check TUI paste artifacts (`/opt/data/pastes/paste_*.txt`) — the token may have landed there instead of `.env`. Move the value into `.env` without echoing it, then delete the paste file. After editing, restart the gateway from outside the process and confirm `telegram` appears in the platforms list of `gateway_state.json`.
- **Telegram new chat / context reset**: A bot cannot open a new chat or session on its own — the user must start it from the client (`/new` or "New Chat"). When the context is full, tell the user to run `/new`; the new session still shares the same memory, vault, and skills, so work continues from where it left off.
- **Discord bot silent**: Must enable **Message Content Intent** in Bot → Privileged Gateway Intents.
- **Slack bot only works in DMs**: Must subscribe to `message.channels` event. Without it, the bot ignores public channels.
- **Windows-specific issues** (`Alt+Enter` newline, WinError 10106, UTF-8 BOM config, line endings): see `references/windows-quirks.md`.

### AgentMail issues
- **Authenticated endpoints return 403**: The health endpoint (`/v0/health`) works without auth, but inbox/pod/message endpoints return 403 when the key is invalid or lacks scope. Verify the key in AgentMail's panel and that it is tied to the inbox (`krc_info@agentmail.to`). A 401 means the auth scheme/header is wrong (use `Authorization: Bearer <token>`).
- **Key storage**: Keep the key in `.env` (`AGENTMAIL_API_KEY` / `EMAIL_API_KEY`) and mirror it into `config.yaml` (`agentmail.api_key`, `email.api_key`). The config holds the working value; `.env` is the source of truth.
- **Permission scoping**: A key may carry `message_read`/`message_write` (so reading/sending messages works) while lacking `inbox_read`/`inbox_list`. Symptom: `GET /v0/inboxes` returns 403 `missing_permission` even though `GET /v0/inboxes/<id>/messages` succeeds. Do not conclude "AgentMail is broken" — fall back to the REST API against the known inbox id (`krc_info@agentmail.to`) and message-level endpoints, or obtain an org-scoped key from the console. A key cannot grant itself permissions it lacks, and cannot create a new key without `api_key_create`; creating a broader key requires the AgentMail console.
- **CLI install**: `agentmail-cli` is an npm package. Global install needs root; install locally with `npm install agentmail-cli` under `$HERMES_HOME` and invoke via `node_modules/.bin/agentmail`. The CLI's `inboxes list` needs `inbox_read`; without it, use REST against the known inbox id.
- **Mismatched/placeholder keys**: `agentmail.api_key` is not in Hermes's recognized config schema, so `hermes config set agentmail.api_key ...` warns "not a recognized config key". If it still holds a placeholder (e.g. `your_google_ai_studio_key_here`) while `email.api_key` (or `.env`) has the real key, mirror it with `hermes config set agentmail.api_key <key> --force`. The `--force` is required to bypass the unrecognized-key guard; the value is still stored in full (display is redacted). Then restart the gateway so the change takes effect.
- **Key pasted in chat or a TUI paste file**: Do not process secrets from chat. If the user pasted it, check `/opt/data/pastes/paste_*.txt`; move the value into `.env` without echoing it, then delete the paste file.

### Auxiliary models not working
If `auxiliary` tasks (vision, compression, session_search) fail silently, the `auto` provider can't find a backend. Either set `OPENROUTER_API_KEY` or `GOOGLE_API_KEY`, or explicitly configure each auxiliary task's provider:
```bash
hermes config set auxiliary.vision.provider <your_provider>
hermes config set auxiliary.vision.model <model_name>
```

- **Vision model may be text-only.** Some models (e.g., reflection/beam) accept text only and fail on image input with 400 "This model accepts text input only." Before relying on image analysis, test with `vision_analyze`; if it fails, switch `auxiliary.vision.provider` to a vision-capable model (gemini) and re-test.
- **Vision provider 401 with a valid-looking key.** OpenRouter keys can list models (200 OK) but fail on vision inference (401 "User not found") if truncated/short. Test with `vision_analyze` before reporting vision as working.

### "Reset permissions" / auto-approving everything
See `references/security-privacy.md` — wipe the "Always allow" stores, don't touch yolo mode.
