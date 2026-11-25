# Contract-first parallel builds

Use when a single deliverable spans many files/modules and several named agents work at once.
The goal is integration without a serial dependency chain and without Alfred writing code inline.

## Procedure

1. **Preflight dependencies once, centrally, before dispatch.** Enumerate the required libraries
   with `importlib.util.find_spec` in one Python probe, install what is missing in a single command,
   then re-check. Parallel agents must not race on a package install or discover a missing import
   halfway through their work.
1a. **Reference sweep before the contract:** read an existing or reference solution in the supplied artifacts before freezing `CONTRACT.md`; convert its method into a short method card (formula, inputs, coefficients, source) and list which methods to keep and which to transfer. Do not start from model memory.
2. **Open the method notebook, then freeze `CONTRACT.md` at the project root before delegating.** Read `/opt/data/Alfredx/YONTEM_DEFTERI.md` first; if a page matches the task domain, copy its method into the contract. If no page exists, the researching agent presents the derived method to Şef for approval before applying it and writing the page. `CONTRACT.md` is the only shared truth for execution.
   Include: absolute project root; Python version and installed libraries; exact Pydantic field names,
   helper method names and signatures; calculator/service/exporter signatures; API endpoint list;
   data file locations and shapes; method-level acceptance criteria for deep modules; the test command; the style gates (SRP, length/nesting limits,
   no hardcoded values, DRY, type hints, Turkish docstrings, no invented standard clause numbers).
   Agents import against this contract instead of guessing each other's interfaces. Start from the reusable domain-neutral contract template kept in the vault root when one exists; keep placeholders (`<KÖK_DİZİN>`, `<GÖREV_ADI>`) so the same template serves ERP, stock, engineering and document tasks alike.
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
   the agent that owns the path; do not patch their files inline. Check `git status` before committing:
   a child may have edited files outside its assigned ownership; review each such diff deliberately
   instead of committing it blindly.

## Independent verification recipe

Run one throwaway probe from the project root after all children finish; assert real output, not status words:

- **Inventory** — file count per owned directory and per output extension; compare against the contract's file list.
- **Data** — parse every JSON; validate example data with the Pydantic `TypeAdapter` from the contract, not by eyeballing field names.
- **Engine** — run every module through the service entry point; assert result rows have the mandatory `Standard` column and that warnings carry a remediation suggestion.
- **Exports** — call the report service for every format and reopen each artifact with its native library (openpyxl, ezdxf, csv, XML parser, PyMuPDF).
- **API** — use `fastapi.testclient.TestClient` in-process instead of launching a server; it exercises the real routes without a background process to clean up.
- **Style gates** — AST parse all modules and flag functions over the contract's line limit; regex-scan standards data for invented clause numbers and the UI bundle for hardcoded locale strings.
- **Numeric truth** — hand-compute one representative calculation (inputs → expected → actual) so self-consistent wrong formulas cannot pass.
- **Limits** — mark runtime checks the environment cannot perform (e.g. no container daemon) as unverified; never write them as "passed".

Keep the probe in the scratch directory and delete it after reporting; it is evidence, not a deliverable.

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
- **In-process API checks beat a running test server** — launching a server adds a process to track and a port to collide with; `TestClient` gives the same route coverage and exits with the probe.
