# Durable & Background Systems

Four systems run alongside the main conversation loop. Quick reference
here; full developer notes live in `AGENTS.md`, user-facing docs under
`website/docs/user-guide/features/`.

### Durable background processes (s6, container)

For a long-running process that must survive session ends and auto-restart on crash (without a full s6-rc service definition):

- Place a `run` script in `/run/service/<name>/run` (chmod +x).
- Tell svscan to rescan: `/command/s6-svscanctl -a /run/service` (no root needed for the scan; the supervise dir becomes root-owned).
- Start with `/command/s6-svc -u /run/service/<name>` (may fail with "Permission denied" if supervise dir is root-owned — in that case svscan usually starts it automatically after the rescan).
- Verify: `ps aux | grep <name>` and check `/run/service/<name>/supervise/`.
- Caveat: `/run` is tmpfs; a host reboot wipes the service dir. For boot persistence, add it to the s6-rc service set (requires root + `s6-rc-compile`).
- Never run duplicate instances — kill any pre-existing background process before enabling supervision.

### Delegation (`delegate_task`)

- **Single:** `delegate_task(tasks=[{goal, context}])`; a batch sends up to
  `delegation.max_concurrent_children` tasks (default **10**) and runs them in
  parallel on worker threads. Exceeding the cap is a runtime error; raising it
  multiplies API spend, so get approval first.
- **Top-level delegations are always background** — the `background` flag is
  deprecated and ignored. Results re-enter as a new message between turns;
  one-shot/cron sessions with no later consumer get them in the same call.
  Never poll a transcript: finish independent work, then end the turn.
- **Child mechanics:** each task builds a fresh `AIAgent` with its own session
  and the goal as its first user message, making its own API calls. Children
  see none of the parent's history — pass everything through `context`. They
  get a *subset* of the parent's tools: `delegate_task`, `clarify`, `memory`,
  `send_message`, `cronjob_manage` and the `delegation`/`kanban` toolsets are
  always removed.
- **Model:** inherited from the parent unless pinned with
  `delegation.provider` / `delegation.model` (or `delegation.base_url`). The
  model-facing schema has no per-task model field.
- **Nested delegation is depth-gated:** role is `orchestrator` only when
  `delegation.orchestrator_enabled` (default true) AND child depth <
  `delegation.max_spawn_depth` (default **1**, flat). With defaults every child
  is `leaf` and cannot call `delegate_task`; raise the depth deliberately.
- **Result contract:** the parent receives a result entry — `status`,
  `summary` (child's final text), `api_calls`, `tokens`, `cost_usd`,
  `tool_trace`, `exit_reason`, `truncated`, optionally `schema_valid` /
  `schema_errors` — never the child's intermediate reasoning. Treat the
  summary as an unverified self-report.
- **Persistence nuance:** live execution is process-local (`/new`, `/stop` or
  process exit interrupts the tree with partial output), but `state.db`'s
  `async_delegations` ledger keeps goal/result JSON, parent session id and
  live transcript paths under `cache/delegation/live/`; those cache logs can
  be pruned. For work that must outlive the process, use `cronjob` or
  `terminal(background=True, notify_on_complete=True)`.

Config: `delegation.*` in `config.yaml`.

### Cron (scheduled jobs)

Durable scheduler — `cron/jobs.py` + `cron/scheduler.py`. Drive it via
the `cronjob` tool, the `hermes cron` CLI (`list`, `add`, `edit`,
`pause`, `resume`, `run`, `remove`), or the `/cron` slash command.

- **Schedules:** duration (`"30m"`, `"2h"`), "every" phrase
  (`"every monday 9am"`), 5-field cron (`"0 9 * * *"`), or ISO timestamp.
- **Per-job knobs:** `skills`, `model`/`provider` override, `script`
  (pre-run data collection; `no_agent=True` makes the script the whole
  job), `context_from` (chain job A's output into job B), `workdir`
  (run in a specific dir with its `AGENTS.md` / `CLAUDE.md` loaded),
  multi-platform delivery.
- **Invariants:** 3-minute hard interrupt per run, `.tick.lock` file
  prevents duplicate ticks across processes, cron sessions pass
  `skip_memory=True` by default, and cron deliveries are framed with a
  header/footer instead of being mirrored into the target gateway
  session (keeps role alternation intact).
- **Session accumulation:** every execution creates its own `state.db`
  session titled from the job name, so N recurring jobs × M days
  accumulates N×M rows. The desktop sidebar lists only sessions in the
  current workspace/profile, so the user can see a few chats while
  `hermes sessions list` shows dozens. When asked why there are so many
  sessions, categorize them first (cron runs, one-off model/fallback
  tests, manual chats) before assuming they are user conversations.
  Default `hermes sessions prune` only removes sessions older than 90
  days, so recent runs never self-clean. For scheduled cleanup use
  `hermes sessions prune --older-than 7d --source cron --yes`: passing
  ANY filter disables the implicit 90-day cutoff (always include an age
  filter), `--source cron` selects cron rows without touching manual
  chats, and test-generated sessions can be targeted with `--title` (one
  title per invocation). Protect keepers with `hermes sessions pin <id>` —
  prune spares pinned rows unless `--include-pinned`; `hermes sessions
  archive` soft-hides instead of deleting. Reduce accumulation at the
  source with `hermes cron create ... --no-agent --script ...` for
  deterministic jobs: no LLM run means no new session. With the gateway
  running, prune routes through the owner endpoint, so no `--force` is
  needed; reclaim file space afterwards with `hermes sessions optimize`
  because SQLite never shrinks on DELETE.

Before recommending NEW jobs, read the existing definitions from `$HERMES_HOME/cron/jobs.json` (a dict with a `jobs` array; each job has `prompt`, `schedule.expr`, `deliver`, `no_agent`, `script`). `hermes cron list` shows names and timing but not prompts, so reading the prompts is what actually prevents duplicate or overlapping suggestions. For alert-only monitors prefer `hermes cron create ... --monitor-script <script>`: an exact-bytes hash of the script output suppresses the agent run while output is unchanged, so the job speaks only on anomalies.

**Model resolution:** a job with `model: null` inherits `model.default`, and agent jobs also use auxiliary models. A retired default model makes every agent job fail at once even when the scheduler is healthy; a broken chain shows as HTTP 404 on the primary followed by a free-tier 429 on the fallback. Fix the default and the auxiliary config with `hermes config set`, then prove it with a real `hermes cron run` of an affected job. `config.yaml` has TWO auxiliary blocks — `model.auxiliary.*` and the top-level `auxiliary.*` that `auxiliary_client` actually reads; changing only the first leaves title generation and compression failing.

**Health audit recipe:** list jobs + status, verify prompt script paths exist, `hermes cron doctor`, `hermes cron status`, one-off `hermes cron run` for every job, re-read `jobs.json` for `ok`/null-error/zero-streak, compare `compute_next_run()` to stored `next_run_at`, `hermes cron incidents ack` stale incidents, then a delivery smoke test. Cron prompts are in the configured timezone, so legacy UTC-offset `next_run_at` values are normalized on the next run — verify with `compute_next_run()` before calling a shifted offset a bug.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### Curator (skill lifecycle)

Background maintenance for agent-created skills. Tracks usage, marks
idle skills stale, archives stale ones, keeps a pre-run tar.gz backup
so nothing is lost.

- **CLI:** `hermes curator <verb>` — `status`, `usage`, `run`, `pause`,
  `resume`, `pin`, `unpin`, `archive`, `restore`, `list-archived`, `prune`,
  `backup`, `rollback`.
- **Slash:** `/curator <subcommand>` mirrors the CLI.
- **Scope:** only touches skills with `created_by: "agent"` provenance.
  Bundled + hub-installed skills are off-limits. **Never deletes** —
  max destructive action is archive. Pinned skills are exempt from
  every auto-transition and every LLM review pass.
- **Cost:** the deterministic inactivity/prune sweep runs for free. The
  aux-model "consolidate overlapping skills into umbrellas" pass is
  **off by default** — opt in with `curator.consolidate: true` or
  `hermes curator run --consolidate`. Routine background curation costs
  zero tokens.
- **Telemetry:** sidecar at `~/.hermes/skills/.usage.json` holds
  per-skill `use_count`, `view_count`, `patch_count`,
  `last_activity_at`, `state`, `pinned`.

Config: `curator.*` (`enabled`, `interval_hours`, `min_idle_hours`,
`stale_after_days`, `archive_after_days`, `backup.*`).
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/curator

### Kanban (multi-agent work queue)

Durable SQLite board for multi-profile / multi-worker collaboration.
Users drive it via `hermes kanban <verb>`; dispatcher-spawned workers
see a focused `kanban_*` toolset gated by `HERMES_KANBAN_TASK`, and
orchestrator profiles can opt into the broader `kanban` toolset. Normal
sessions still have zero `kanban_*` schema footprint unless configured.

- **CLI verbs (common):** `init`, `create`, `list` (alias `ls`),
  `show`, `assign`, `link`, `unlink`, `comment`, `complete`, `block`,
  `unblock`, `archive`, `tail`. Less common: `watch`, `stats`, `runs`,
  `log`, `dispatch`, `daemon`, `gc`.
- **Worker/orchestrator toolset:** `kanban_show`, `kanban_complete`,
  `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`,
  `kanban_link`; profiles that explicitly enable the `kanban` toolset
  outside a dispatcher-spawned task also get `kanban_list` and
  `kanban_unblock` for board routing.
- **Dispatcher** runs inside the gateway by default
  (`kanban.dispatch_in_gateway: true`) — reclaims stale claims,
  promotes ready tasks, atomically claims, spawns assigned profiles.
  Auto-blocks a task after `failure_limit` consecutive spawn failures
  (default 2; configurable via `kanban.failure_limit` or per-task
  `max_retries`).
- **Isolation:** board is the hard boundary (workers get
  `HERMES_KANBAN_BOARD` pinned in env); tenant is a soft namespace
  within a board for workspace-path + memory-key isolation.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban
