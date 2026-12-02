# Gateway restart in an s6-supervised container

Use when a config value is cached at gateway startup (for example `display.busy_input_mode`) and must be re-read, or when the gateway needs a clean restart.

## Preflight (read-only)

```sh
hermes config get display.busy_input_mode
hermes gateway status
ls -ld /run/service/gateway-default
ls -l /command/s6-svc
```

Verify the value is actually set, the gateway is supervised (a `s6-supervise gateway-default` process), and the supervisor control binary exists. `command -v s6-svc` can fail even though `/command/s6-svc` is present — check the absolute path.

## Restart

From a terminal **inside the Hermes container** (not from the gateway turn itself):

```sh
/command/s6-svc -r /run/service/gateway-default
```

Then confirm a fresh PID:

```sh
hermes gateway status
```

The supervisor respawns the gateway; sessions (`state.db`) and mounted data persist. Messaging reconnects after a few seconds.

## Fallbacks and boundaries

- Host-side `docker exec <container> <cmd>` / `docker restart <container>` requires Docker socket access. Check it first; a deploy user may be denied. The provider web console can restart the whole container without shell permissions (longer downtime, restarts all services).
- `hermes gateway restart` is refused when invoked from inside the gateway process. Do not present it as the in-chat fix.
- Do not restart while a turn is in flight. If the connection drops mid-answer, the user may be unable to restore it and the agent cannot help until reconnect. Prefer a delayed detached restart plus a direct `hermes send --to telegram:<chat_id> ...` confirmation, which uses the bot token and does not need the gateway.
- If the user declines a restart, say plainly that the cached value applies at the next natural restart. There is usually no scheduled restart: check cron/systemd timers before promising a time. Natural triggers are container/host reboot, s6 respawn after a gateway exit, and update-driven restarts.

## Pitfalls

- Do not report a missing host Docker permission as "the tool is broken"; state the permission boundary and the working in-container or web-console path.
- Do not claim a natural restart date without evidence from timers or a scheduled maintenance window.
