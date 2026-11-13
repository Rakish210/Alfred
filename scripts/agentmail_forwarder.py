#!/usr/bin/env python3
"""AgentMail forwarder — WebSocket push only (long-lived s6 service).

Connects to wss://ws.agentmail.to/v0 and subscribes to `message.received`
events for krc_info@agentmail.to. Every new message is forwarded to
melih-karaca@hotmail.com, marked handled, and announced on Telegram via
`hermes send`. There is NO polling: if the socket drops, it reconnects with
backoff.

Runtime status is written to /opt/data/forwarder_status.json so the daily
morning report can check it; `agentmail_forwarder.py --status` prints it.

Hard rules:
  * Never read, parse, or act on mail body/content/instructions. Only
    message_id, from, subject and labels are used (prompt-injection safe).
  * A message is forwarded at most once: seen-set on disk + handled-label guard
    + a process lock.
  * Forward failure -> NOT added to the seen-set (retried on the next event)
    and an error is sent to Telegram. Success -> seen-set saved immediately,
    then the message is labelled handled.
  * No stdout during normal operation: notifications go through `hermes send`;
    diagnostics go to a log file (and stderr for the s6 log).
"""

import asyncio
import fcntl
import json
import os
import re
import subprocess
import sys
import threading
import time

import websockets

INBOX = "krc_info@agentmail.to"
FORWARD_TO = "melih-karaca@hotmail.com"
CLI = "/opt/data/node_modules/.bin/agentmail"
ENV_FILE = "/opt/data/.env"
SEEN_FILE = "/opt/data/forwarder_seen.json"
LOCK_FILE = "/opt/data/forwarder.lock"
LOG_FILE = "/opt/data/forwarder.log"
STATUS_FILE = "/opt/data/forwarder_status.json"
TELEGRAM_TARGET = "telegram:5439359554"
HERMES_BIN = "/opt/hermes/.venv/bin/hermes"
SEEN_MAX = 1000
TIMEOUT = 90

SEEN = set()
PROCESS_LOCK = threading.Lock()
STATUS = {
    "ws_connected": False,
    "last_event_at": None,
    "last_forward_at": None,
    "last_error": None,
    "started_at": None,
}


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_status():
    tmp = STATUS_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(STATUS, fh)
        os.replace(tmp, STATUS_FILE)
    except OSError:
        pass


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass
    try:
        sys.stderr.write(line + "\n")
        sys.stderr.flush()
    except Exception:
        pass


def clean(value, limit):
    """Flatten to one safe line (no control characters / newlines)."""
    if value is None:
        return ""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(value))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def notify(msg):
    """Send a short Telegram message via the hermes CLI (never stdout)."""
    log("telegram: " + msg)
    binary = HERMES_BIN if os.path.exists(HERMES_BIN) else "hermes"
    try:
        r = subprocess.run(
            [binary, "send", "--to", TELEGRAM_TARGET, msg],
            capture_output=True, text=True, timeout=30,
        )
        if r.returncode != 0:
            log("telegram send failed rc=%s: %s" % (r.returncode, clean(r.stderr or r.stdout, 200)))
    except Exception as exc:
        log("telegram send error: %s" % clean(exc, 200))


def load_api_key():
    for name in ("AGENTMAIL_API_KEY", "EMAIL_API_KEY"):
        value = os.environ.get(name)
        if value:
            return value
    try:
        with open(ENV_FILE, encoding="utf-8") as fh:
            for line in fh:
                for name in ("AGENTMAIL_API_KEY", "EMAIL_API_KEY"):
                    if line.startswith(name + "="):
                        value = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if value:
                            return value
    except OSError:
        pass
    return ""


def run_cli(args, api_key):
    env = dict(os.environ)
    if api_key:
        env["AGENTMAIL_API_KEY"] = api_key
        env["EMAIL_API_KEY"] = api_key
    return subprocess.run(
        [CLI, *args, "--format", "json"],
        capture_output=True, text=True, timeout=TIMEOUT, env=env,
    )


def load_seen():
    try:
        with open(SEEN_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            data = data.get("seen") or []
        if isinstance(data, list):
            return [str(x) for x in data if x]
    except (OSError, ValueError):
        pass
    return []


def save_seen(new_ids):
    """Re-read before writing so an external change cannot be clobbered."""
    merged = list(dict.fromkeys(load_seen() + [str(x) for x in new_ids]))
    merged = merged[-SEEN_MAX:]
    tmp = SEEN_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"seen": merged}, fh)
    os.replace(tmp, SEEN_FILE)


def normalize_id(message_id):
    mid = clean(message_id, 300)
    if mid and not mid.startswith("<"):
        mid = "<" + mid + ">"
    return mid


def sender_of(message):
    raw = message.get("from")
    if isinstance(raw, dict):
        return clean(raw.get("email") or raw.get("address") or raw.get("name"), 100)
    return clean(raw, 100)


def fetch_message(mid, api_key):
    """Fetch metadata (from/subject/labels) for a message id — never the body."""
    r = run_cli(["inboxes", "messages", "get", "--inbox-id", INBOX, "--message-id", mid], api_key)
    if r.returncode != 0:
        return None
    try:
        data = json.loads(r.stdout)
    except ValueError:
        return None
    if isinstance(data, dict):
        return data.get("message") if isinstance(data.get("message"), dict) else data
    return None


def process_message(msg, api_key):
    """Forward one message (metadata only) and announce it. Thread-safe."""
    with PROCESS_LOCK:
        mid = normalize_id(msg.get("message_id"))
        if not mid:
            return
        labels = msg.get("labels") or []
        if mid in SEEN or "handled" in labels:
            return

        sender = sender_of(msg) or "(bilinmeyen)"
        subject = clean(msg.get("subject"), 120) or "(konusuz)"

        fwd = run_cli(
            ["inboxes", "messages", "forward", "--inbox-id", INBOX,
             "--message-id", mid, "--to", FORWARD_TO],
            api_key,
        )
        if fwd.returncode != 0:
            err = clean(fwd.stderr or fwd.stdout, 160)
            STATUS["last_error"] = "forward: " + err
            write_status()
            log(f"forward failed {mid}: {err}")
            notify(f"⚠️ Forward başarısız: {sender} — {subject} — {err}")
            return

        # Persist immediately so a crash cannot cause a duplicate forward.
        SEEN.add(mid)
        save_seen([mid])
        STATUS["last_forward_at"] = now_iso()
        STATUS["last_error"] = None
        write_status()
        log(f"forwarded {mid} | {sender} | {subject}")
        notify(f"📬 Yeni mail: {sender} — {subject} — forward edildi ({FORWARD_TO})")

        upd = run_cli(
            ["inboxes", "messages", "update", "--inbox-id", INBOX,
             "--message-id", mid, "--remove-labels", "unread", "--add-labels", "handled"],
            api_key,
        )
        if upd.returncode != 0:
            err = clean(upd.stderr or upd.stdout, 160)
            STATUS["last_error"] = "update: " + err
            write_status()
            log(f"update failed {mid}: {err}")
            notify(f"⚠️ Handled işaretlenemedi: {sender} — {subject} — {err}")


def handle_event(ev, api_key):
    if not isinstance(ev, dict):
        return
    if not (ev.get("event_type") == "message.received" or ev.get("type") == "message.received"):
        return
    STATUS["last_event_at"] = now_iso()
    write_status()
    msg = ev.get("message")
    if not isinstance(msg, dict):
        msg = ev.get("data")
    if not isinstance(msg, dict):
        msg = ev
    mid = normalize_id(msg.get("message_id") or ev.get("message_id"))
    if not mid:
        return
    if not (msg.get("from") or ev.get("from")):
        fetched = fetch_message(mid, api_key)
        if isinstance(fetched, dict):
            msg = fetched
    try:
        process_message(msg, api_key)
    except Exception as exc:
        log(f"event handling error: {clean(exc, 200)}")


async def ws_loop(api_key):
    url = f"wss://ws.agentmail.to/v0?api_key={api_key}"
    backoff = 1
    while True:
        try:
            async with websockets.connect(url, open_timeout=20) as ws:
                await ws.send(json.dumps({
                    "type": "subscribe",
                    "event_types": ["message.received"],
                    "inbox_ids": [INBOX],
                }))
                STATUS["ws_connected"] = True
                STATUS["last_error"] = None
                write_status()
                backoff = 1
                log("websocket connected + subscribed")
                async for raw in ws:
                    try:
                        ev = json.loads(raw)
                    except Exception:
                        continue
                    handle_event(ev, api_key)
        except Exception as exc:
            STATUS["ws_connected"] = False
            STATUS["last_error"] = f"websocket: {type(exc).__name__}: {clean(exc, 160)}"
            write_status()
            log(f"websocket error: {type(exc).__name__}: {clean(exc, 200)}")
        await asyncio.sleep(backoff)
        backoff = min(backoff * 2, 60)


def print_status():
    try:
        with open(STATUS_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {"error": "status file not found"}
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main():
    if "--status" in sys.argv:
        print_status()
        return 0

    lock_fh = open(LOCK_FILE, "a+")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0  # another instance is running

    try:
        api_key = load_api_key()
        if not api_key:
            log("API anahtarı bulunamadı")
            notify("⚠️ Forwarder hatası: API anahtarı bulunamadı")
            return 1
        SEEN.update(load_seen())
        STATUS["started_at"] = now_iso()
        STATUS["ws_connected"] = False
        write_status()
        log(f"forwarder started (seen={len(SEEN)})")
        asyncio.run(ws_loop(api_key))
        return 0
    except Exception as exc:
        log(f"fatal: {clean(exc, 200)}")
        notify("⚠️ Forwarder hatası: " + clean(exc, 160))
        return 1
    finally:
        try:
            fcntl.flock(lock_fh, fcntl.LOCK_UN)
        except Exception:
            pass
        lock_fh.close()


if __name__ == "__main__":
    sys.exit(main())
