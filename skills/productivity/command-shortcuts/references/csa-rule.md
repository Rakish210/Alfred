# csa Rule Documentation

## Rule
When user types "csa", clear all sessions EXCEPT the current conversation. No confirmation prompt "evet/hayır" — the command executes automatically. The current conversation is always preserved.

## Execution
The agent performs the cleanup inline; there is no built-in csa handler. Enumerate authoritative sessions with `hermes sessions list` (the store is `state.db`; `sessions/` files and `sessions.json` are routing mirrors/dumps, not the session list), exclude `$HERMES_SESSION_ID`, then delete each id with `hermes sessions delete --yes <id>` and re-list to verify. See SKILL.md for the copy-pasteable loop and `hermes-agent` for deletion pitfalls.

## Recording the cleanup
Append an outcome entry to `Wiki/log.md` in the standard format: inventory count, the kept session id, each deleted id, and the post-delete verification (`sessions list` / `sessions stats`). Commit with a scoped `git add Wiki/log.md` — never `git add -A`, because the vault commonly carries unrelated dirty files owned by other work; verify with `git diff -- Wiki/log.md` before committing, then push. State in the report which files were left untouched.

## Why the visible count differs
The desktop sidebar shows only sessions for the current workspace/profile; cron runs use other workspaces and gateway session keys, so the user may see a handful of chats while `hermes sessions list` returns many more. Cron jobs create one session per execution. When asked what the extra sessions were, categorize them (cron runs, one-off model/fallback tests, manual chats) before deleting — do not assume they were user conversations.

## Caveats
- csa affects only other session contexts — it does NOT clear the current conversation thread.
- The rule exists in both the skill library and memory; keep both stores in sync.