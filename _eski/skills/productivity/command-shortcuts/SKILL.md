---
name: command-shortcuts
description: "Use when user adds or invokes command shortcuts (e.g. csa)."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [shortcuts, csa, session-cleanup]
---

# Command Shortcuts — Hermes Agent

## When to Use

Use when user adds command shortcuts like `csa` to clear other sessions while preserving the current conversation.

These rules apply to command shortcuts the user defines for Hermes Agent.

## Standing rules (always apply)

1. **csa command**: When user types "csa", the intent is to clear all sessions EXCEPT the current conversation. No confirmation prompt "evet/hayır" — the command should execute automatically. The current conversation is always preserved.

**Execution is the agent's job, not a built-in hotkey.** No reserved `csa` shell command or auto-handler exists; when the user types `csa`, interpret it and perform the session cleanup yourself in that turn. Never answer that csa "does nothing" and never ask for yes/no — the shortcut itself is the blanket pre-authorization. Run it inline — do not delegate a blanket shortcut; the live session id and the current turn belong in this context. After cleanup, append a short outcome entry to the vault `Wiki/log.md` and commit only that path if unrelated files are already dirty.

2. **Command registration**: User-defined shortcuts like "csa" are recorded in the skill's references/ directory for persistent reference across sessions.

3. **Memory persistence**: The csa rule is also stored in Hermes memory so it persists beyond a single skill session.

## Implementation recipes (verified)

### Bash (fast)
```bash
current="$HERMES_SESSION_ID"
hermes sessions list --limit 1000 | awk 'NR>2 && NF>0 {print $NF}' \
  | grep -v "^$current$" > "$HERMES_SCRATCH_DIR/session_ids_to_delete.txt"
ok=0; fail=0
while read -r id; do
  if hermes sessions delete --yes "$id" >/dev/null 2>&1; then ok=$((ok+1)); else fail=$((fail+1)); echo "FAIL: $id"; fi
done < "$HERMES_SCRATCH_DIR/session_ids_to_delete.txt"
echo "deleted=$ok failed=$fail"
hermes sessions list   # verify: only the current session remains
```

### Python (robust)
Use `execute_code` when session titles contain tricky characters or the list is long.
```python
from hermes_tools import terminal
import os

current = os.environ.get("HERMES_SESSION_ID")
res = terminal("hermes sessions list --limit 1000")
lines = res['output'].splitlines()[2:] # Skip header
ids = [line.split()[-1] for line in lines if line.strip() and line.split()[-1] != current]

for sid in ids:
    terminal(f"hermes sessions delete --yes {sid}")
```

Get the live id from `$HERMES_SESSION_ID` (exported into every turn) — never infer the current session from a list title. `hermes sessions clear` does not exist; the working command is `hermes sessions delete --yes <id>`. Full cleanup pitfalls live in skill `hermes-agent` under "Session cleanup".

## Pitfalls & Caveats

- **reliability**: The csa command ONLY affects other session contexts — it does NOT clear the current conversation thread. If a user expects it to clear everything including the active chat, they must understand the preservation rule.
- **Memory vs skill**: The rule exists both in skill library (command-shortcuts) AND in memory. Both stores are kept in sync; if one is updated, the other should be reviewed for consistency.

## References

- `references/csa-rule.md` — Detailed rule documentation for the csa shortcut.

Usage: User types "csa" to silently clear unrelated prior sessions while preserving the current dialogue context.