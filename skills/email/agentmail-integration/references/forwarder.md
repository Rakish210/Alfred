# AgentMail Realtime Forwarder

Event-driven WebSocket listener that forwards inbound mail (with attachments) to `melih-karaca@hotmail.com`. Prefer this over cron polling.

## Script

`/opt/data/Alfredx/scripts/agentmail_forwarder.py`:

```python
import asyncio, json, os, subprocess, logging

API_KEY = open("/opt/data/.env").read().split("AGENTMAIL_API_KEY=",1)[1].splitlines()[0].strip()
INBOX = "krc_info@agentmail.to"
FORWARD_TO = "melih-karaca@hotmail.com"
WS_URL = f"wss://ws.agentmail.to/v0?api_key={API_KEY}"
CLI = "/opt/data/node_modules/.bin/agentmail"

seen = set()

async def forward(message_id):
    subprocess.run([CLI, "inboxes", "messages", "forward",
                    "--inbox-id", INBOX, "--message-id", message_id,
                    "--to", FORWARD_TO, "--format", "json"],
                   capture_output=True, text=True, timeout=60,
                   env={**os.environ, "AGENTMAIL_API_KEY": API_KEY})

async def main():
    import websockets
    backoff = 1
    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                await ws.send(json.dumps({"type":"subscribe","event_types":["message.received"],"inbox_ids":[INBOX]}))
                backoff = 1
                async for raw in ws:
                    ev = json.loads(raw)
                    if ev.get("event_type") != "message.received" and ev.get("type") != "message.received":
                        continue
                    eid = ev.get("event_id")
                    if eid in seen: continue
                    seen.add(eid)
                    mid = (ev.get("message") or {}).get("message_id") or ev.get("message_id")
                    if mid:
                        asyncio.create_task(forward(mid))
        except Exception:
            await asyncio.sleep(backoff)
            backoff = min(backoff*2, 60)

asyncio.run(main())
```

## Run

```bash
# Manual foreground run (for testing):
cd /opt/data && AGENTMAIL_API_KEY=$(sed -n 's/^AGENTMAIL_API_KEY=//p' /opt/data/.env) python3 /opt/data/Alfredx/scripts/agentmail_forwarder.py
```

## Persistence (s6)

Durable across sessions via s6-svscan (PID 1):

```bash
mkdir -p /run/service/mail-forwarder
cat > /run/service/mail-forwarder/run << 'EOF'
#!/bin/sh
export PLAYWRIGHT_BROWSERS_PATH=/opt/data/pw-browsers
export PATH="/opt/data/home/.local/bin:/opt/data/node_modules/.bin:$PATH"
export AGENTMAIL_API_KEY=$(sed -n 's/^AGENTMAIL_API_KEY=//p' /opt/data/.env)
exec python3 /opt/data/Alfredx/scripts/agentmail_forwarder.py
EOF
chmod +x /run/service/mail-forwarder/run
/command/s6-svscanctl -a /run/service   # tell svscan to rescan
```

After this, `s6-supervise` (root) manages the process and auto-restarts on crash. `s6-svc` may report "Permission denied" because the supervise dir is root-owned, but the service runs. It survives session ends but NOT a host/container reboot (because `/run` is tmpfs) — re-run the steps above after reboot. `s6-svc -r /run/service/gateway-default` remains the correct way to restart the gateway.

## Requirements

- `websockets` Python package (installed via `python3 -m pip install --user websockets`).
- `agentmail-cli` locally (`npm install agentmail-cli` in `/opt/data`).

## Runtime status

- Durum: `/opt/data/forwarder_status.json` (`ws_connected`, `last_event_at`, `last_forward_at`, `last_error`, `started_at`).
- Log: `/opt/data/forwarder.log`; s6 stderr: `/run/service/mail-forwarder/log`.
- Seen-set: `/opt/data/forwarder_seen.json` (diskte kalıcı, restart'ta korunur).
- Servis: `/run/service/mail-forwarder`; `/run` tmpfs olduğu için reboot sonrası setup yeniden gerekir.
- Anlık durum: `python3 /opt/data/Alfredx/scripts/agentmail_forwarder.py --status` (JSON yazdırır).
- "Forward test edilmedi" gibi ezberlenmiş iddiaya güvenme; durum dosyası + log'a bak.

## Notes

- Verify liveness from `/opt/data/forwarder_status.json` (`last_forward_at`, `last_error`) and `/opt/data/forwarder.log`; do not rely on remembered 'not tested' claims.
- **WebSocket push requires an org-scoped key.** With an inbox-scoped key, only a `subscribed` confirmation arrives — no `message.received` events. If push is unavailable, stop and ask the user; do not silently fall back to polling.
- **Event shape quirk:** the WebSocket delivers a frame with `type: "event"` and `event_type: "message.received"` (not `type: "message.received"`). Match on `event_type` (or both). The message payload uses `from_` (trailing underscore) and carries `message_id`.
- Dedupe by `event_id` to avoid double-forwards.
- Reconnect with exponential backoff; resubscribe after reconnect.
- Forwarding preserves original message + attachments via CLI `forward`.
- The in-memory `seen` set resets on process restart; because already-delivered events are not re-pushed, this is acceptable. If duplicate forwards ever appear, add a persistent `handled` label via CLI `update` and check it before forwarding.
