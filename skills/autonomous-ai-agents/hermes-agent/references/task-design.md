# Task Design for Autonomous / Long-Running Work

Lessons from running multi-agent and long-horizon tasks. Load when
planning or dispatching a task that runs longer than a single turn or
spans multiple agents.

## Define the deliverable first

- A long task without a concrete, verifiable deliverable produces
  shallow busywork. Before starting, state in one sentence what exists
  at the end that did not exist at the start (a file, a report, a
  working script, a sent email). If you cannot state it, the task is
  not ready to run.
- Prefer a small number of real, usable artifacts over a large number
  of generated files. "10 hours of agents writing to folders" is not a
  deliverable.
- Mixed formats (code + docs + data + images) are fine, but each must
  be independently useful and verifiable, not scaffolding for its own
  sake.

## Free-model quality caveat

- Free models (Nous Portal free tier, OpenRouter free) produce shallow,
  fast output. A 10-hour autonomous run on free models tends to yield
  thin artifacts. Calibrate expectations: either accept shallow output,
  or get explicit user approval before switching to a paid model.
- Never silently upgrade to a paid model mid-task. Paid-model use
  requires explicit user approval (standing rule).

## Prefer short, focused tasks

- Break a large goal into independently verifiable phases (each with its
  own deliverable and checkpoint). A single 10-hour monolithic run is
  fragile; six 1-2 hour phases with checkpoints recover better.
- Checkpoints must block: no phase advances until the previous
  deliverable is verified. Skipping checkpoints turns a multi-phase
  task into an uncontrolled batch.
- When a phase produces low-quality output, stop and report rather than
  continuing to the next phase.

## Synchronization

- In multi-agent work, one agent (Atlas/PM role) owns the checkpoint
  log and gates phase transitions. Agents do not advance on their own.
- Dedupe and idempotency: any repeated or retried step must not
  duplicate side effects (emails, file writes, forwards).

## Abort conditions

- Abort and report when: 2 consecutive phase rollbacks, critical data
  loss, user "abort" instruction, or a request to use a paid model
  without approval.
- On abort, archive partial outputs with an `ABORTED_` prefix and write
  a short report. Do not leave a half-finished task appearing complete.

## Anti-patterns

- Do not pad duration with repetitive work ("2+2" loops) to hit an hour
  target. Duration is a side effect of real work, not a goal.
- Do not claim a task is complete when outputs are shallow or unverified.
- Do not run a long task on vague deliverables and hope quality emerges.
