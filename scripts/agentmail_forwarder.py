#!/usr/bin/env python3
import asyncio, json, os, subprocess, logging

API_KEY = os.environ.get("AGENTMAIL_API_KEY") or open("/opt/data/.env").read().split("AGENTMAIL_API_KEY=",1)[1].splitlines()[0].strip()
INBOX = "krc_info@agentmail.to"
FORWARD_TO = "melih-karaca@hotmail.com"
WS_URL = f"wss://ws.agentmail.to/v0?api_key={API_KEY}"
CLI = "/opt/data/node_modules/.bin/agentmail"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("forwarder")

seen = set()

async def forward(message_id):
    r = subprocess.run(
        [CLI, "inboxes", "messages", "forward",
         "--inbox-id", INBOX, "--message-id", message_id,
         "--to", FORWARD_TO, "--format", "json"],
        capture_output=True, text=True, timeout=60,
        env={**os.environ, "AGENTMAIL_API_KEY": API_KEY},
    )
    log.info("forward %s -> %s rc=%s %s", message_id, FORWARD_TO, r.returncode, r.stdout.strip()[:200])
    if r.returncode != 0:
        log.error("stderr: %s", r.stderr.strip()[:500])

async def handle_event(ev):
    eid = ev.get("event_id")
    if eid in seen:
        return
    seen.add(eid)
    msg = ev.get("message") or {}
    mid = msg.get("message_id") or ev.get("message_id")
    if not mid:
        log.warning("no message_id in event: %s", ev)
        return
    await forward(mid)

async def main():
    import websockets
    backoff = 1
    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                sub = {"type": "subscribe", "event_types": ["message.received"], "inbox_ids": [INBOX]}
                await ws.send(json.dumps(sub))
                log.info("subscribed to %s", INBOX)
                backoff = 1
                async for raw in ws:
                    try:
                        ev = json.loads(raw)
                    except Exception:
                        log.warning("bad json: %s", raw[:200])
                        continue
                    log.info("event: %s", json.dumps(ev)[:300])
                    if ev.get("event_type") == "message.received" or ev.get("type") == "message.received":
                        asyncio.create_task(handle_event(ev))
        except Exception as e:
            log.warning("ws error/reconnect: %s", e)
            await asyncio.sleep(backoff)
            backoff = min(backoff*2, 60)

if __name__ == "__main__":
    asyncio.run(main())
PYEOF