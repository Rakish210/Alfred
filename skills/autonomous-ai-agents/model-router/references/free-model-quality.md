# Raising free-model output quality

Use when the user wants a named agent's output to reach paid-model grade while staying on free models, or asks how to strengthen an agent before a concrete project exists.

## Priority of levers (highest return first)

1. **Persistent context** — one short context file (AGENTS.md / CLAUDE.md style) with architecture, taboos, test commands, recurring mistakes. Cheap models start cold; this file is their memory. Keep the main file short and move detail to `references/`, because long context degrades cheap models.
2. **Verification loop** — require real command output as evidence: a failing test must be shown before implementation, GREEN is the minimum code that passes, REFACTOR reruns tests. Never treat a reported result as a result without its output. For numeric/engineering constants, require an external oracle (published formula source or reference library); a cheap model cannot recall exact coefficients, and self-generated reference values let wrong constants pass their own tests. Keep a version-controlled method card per deep module (formula, inputs, coefficients, source) so the model reads the method instead of recalling it — a standard name without its formula is not an oracle. Divide complex work into modules: one module per child run, rerun every earlier module's tests as regression, and stop between modules to re-anchor context.
3. **Self-review** — diff-level checklist: side effects, secret leakage, regression test added, test evidence present, rollback point.
4. **Decomposition** — plan → single-change step → test → commit. Keep architecture decisions with the user, or with a stronger model only on approval.
5. **Measurement** — log model, prompt/skill, revision count and test pass rate per significant job; report which combination actually worked. Without this, improvement is impression. For a multi-module task keep a per-module table with these columns: module | date | model | difficulty | duration | api calls | revisions | tests passed | observed limit | human intervention. Write "unknown" where a value was not actually measured — a guessed metric is fabrication.
6. **Model routing** — mechanical work to the cheapest model; design and critical decisions to a stronger model only with approval.
7. **Guardrails** — git checkpoint before edits; no forced history rewrites; ask before adding dependencies.

## Procedure

1. Inventory existing durable rules first — `/opt/data/Alfredx/agents_list.md`, relevant skills, any project context file. General rules often already exist; strengthen them instead of creating duplicates.
2. If there is no active project, strengthen the general agent skills rather than a project-level context file.
3. If the user has not picked a direction, offer one focused choice of lever and wait for the answer (standing preference; see `alfred-conventions`).
4. Delegate the implementation to the owning named agent (code and infrastructure → Byte) with concrete acceptance criteria.
5. Tighten skills in place: one canonical section plus one-line references from related skills. Do not create a new skill for each improvement.

## Pitfalls

- Raising the difficulty tier does not supply domain depth: routing to a stronger free model without a method card still produces label-correct, method-wrong output. Supply the reference first, or ask for approval.
- State the honest ceiling: a free model's judgment cannot be made identical to a paid model's; the realistic target is a large narrowing of the gap via evidence and process, not parity. Do not promise equivalence without that caveat.
- Do not fabricate or paraphrase test results; the command output is the evidence.
- For "does it already exist?" questions, inspect the files read-only before answering; report exactly what exists and what is missing rather than answering from memory.
- Do not add a second copy of a lesson: search the skill and its references for the rule and strengthen the existing one.
- A delegated agent's self-report is not verification; re-read the changed files before reporting success.
- Run the tests yourself as Alfred, not only inside the child, using the exact plain command the user will run: the child may report an oracle-rich result that your environment cannot reproduce (e.g. tests skipped without a locally installed reference library), and a private `PYTHONPATH` can hide sibling-import failures that break the delivered project (fix: `conftest.py`, see `test-driven-development` → Verify GREEN). Report both counts with their cause rather than repeating the child's number.
