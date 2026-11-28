# Read-only Runtime State Audit

Use when the user asks for a current-state / architecture verification ("read-only audit", "sadece kontrol", "what is actually running"). Deliverable: a short report or table backed by real command output, plus an explicit "could not verify" section.

## Procedure (order matters)

1. **Set the boundary.** No writes, no config edits, no restarts. Never print secret values — mask token/key patterns before showing any command output.
2. **Privileges.** `id; whoami; pwd; echo EUID=$EUID; grep -E '^(Uid|Gid|CapEff|CapPrm):' /proc/self/status; command -v sudo`. Report the numeric effective UID, not just the account name; zero capabilities means no root path even when root-owned supervisor processes are visible.
3. **MCP.** Parse config.yaml for `mcp*` / `mcp_servers` keys (print key names and types only), run `hermes mcp list` (authoritative for configured servers), check plugins for `mcp-serve`, and grep logs for `/api/mcp` rejections. Distinguish configured servers from actually connected / tool-discovered ones; rejected inbound probes are not connections.
4. **Skills.** Count three populations and label each: on-disk `find $HERMES_HOME/skills -name SKILL.md | wc -l`, discoverable (`hermes skills list` footer or `skills_list()`), and any historical figure in vault notes. The CLI table truncates long names with `…` — match by prefix when diffing names or you will invent missing skills. Files outside the catalog are installed-but-not-discoverable, not deleted.
5. **Model.** Separate config default, router `MODEL_TABLE`, runtime fallback chain, and the actual session. Verify the last one read-only from `state.db` using `$HERMES_SESSION_ID`; system metadata is secondary and the UI dropdown is last (see Hard Invariants).
6. **Named agents.** Check `ps -eo pid,user,args | grep -i hermes`, session titles and `source` counts in `state.db`, and `$HERMES_HOME/profiles`. Role names in a conventions skill or an agent roster are prompt labels, not processes; `delegate_task` children are short-lived isolated contexts. Do not infer a persistent agent from a name in a document.
7. **Close with explicit uncertainty.** List what could not be verified and why; never fill gaps with plausible architecture.

## Pitfalls

- Check logs for `primary provider resolve failed` before blaming a fallback provider's 429/quota: a broken primary credential makes the scheduler fall back, so the visible error is a symptom.
- `hermes skills list` counts enabled/discoverable skills, not SKILL.md files on disk; historical totals drift after merges and deletions. Always say which population a number describes.
- `state.db` tables differ: chat sessions live in `sessions`; delegated runs leave their durable trail in `async_delegations` (goal/result JSON, transcript paths). No delegate-marked `sessions` row does not mean delegation was never used.
- A missing config section is a finding, not a guess: say defaults apply and name the defaults you verified in source.
- Do not turn an audit into remediation. Propose actions as a numbered list and wait for per-item approval.
