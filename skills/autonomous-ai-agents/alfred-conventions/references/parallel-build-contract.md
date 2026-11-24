# Contract-first parallel builds

Use when a single deliverable spans many files/modules and several named agents work at once.
The goal is integration without a serial dependency chain and without Alfred writing code inline.

## Procedure

1. **Preflight dependencies once, centrally, before dispatch.** Enumerate the required libraries
   with `importlib.util.find_spec` in one Python probe, install what is missing in a single command,
   then re-check. Parallel agents must not race on a package install or discover a missing import
   halfway through their work.
2. **Freeze `CONTRACT.md` at the project root before delegating.** It is the only shared truth.
   Include: absolute project root; Python version and installed libraries; exact Pydantic field names,
   helper method names and signatures; calculator/service/exporter signatures; API endpoint list;
   data file locations and shapes; the test command; the style gates (SRP, length/nesting limits,
   no hardcoded values, DRY, type hints, Turkish docstrings, no invented standard clause numbers).
   Agents import against this contract instead of guessing each other's interfaces.
3. **Put an exclusive file-ownership table in the contract.** Every path belongs to exactly one
   agent, and each child's context repeats: "write only these paths — another agent owns the rest".
   Non-overlapping ownership is what makes concurrent dispatch safe.
4. **Dispatch all tasks in one `delegate_task` call.** Children know nothing of the parent
   conversation, so each `context` must contain: named role, instruction to read the contract first,
   owned paths, style gates, the exact verification command, and "report real command output; never
   report an unrun result". Tell children that another agent may still be writing dependency modules,
   so a transient import error warrants a short retry rather than editing outside their ownership.
5. **Announce the named agents to Şef, then end the turn.** Background results arrive only after the
   turn ends; a one-line status is enough, do not answer from partial inspection.
6. **Verify as Alfred when results arrive.** Recompute counts, list files on disk, run the tests and
   the generation script yourself. A child's "done" is a self-report. Fix gaps by re-delegating to
   the agent that owns the path; do not patch their files inline.

## Pitfalls

- **Overlapping ownership invites silent overwrites** — parallel agents write at the same time, so two
  agents touching one file lose work with no error; make the ownership table exhaustive.
- **An implicit interface is an integration bug** — parallel agents cannot ask each other; if the
  contract omits one field name or method signature, each invents a different one and the assembled
  project fails at import time.
- **Installing dependencies inside children wastes their budget and creates races** — install once
  before dispatch and record the installed versions in the contract.
- **A summary is not evidence** — run the exact test/generation command and read its output before
  reporting success; child tallies and status words drift.
- **Do not create a Hermes profile per role** — roles are named in the agent list and carried in the
  child's context; separate profiles fragment skills and memory.
