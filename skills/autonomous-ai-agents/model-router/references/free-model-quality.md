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

## Persona and standing-rule adherence is model-dependent

USER.md/MEMORY.md content is prompt text, not a runtime gate. After a model switch a weaker model can revert to the default `SOUL.md` identity ("Hermes Agent") and to the universal "Finishing the job" direct-action guidance, dropping the user's "Şef/Alfred" address and the named-agent delegation rule even though the same prompt was sent. Treat this as model adherence, not a memory/profile/config failure.

Diagnose before changing config:
1. Confirm the prompt is identical for both models — build it locally with `from run_agent import AIAgent` + `from agent.system_prompt import build_system_prompt` (`cd /opt/hermes`, `HERMES_HOME=/opt/data`, `/opt/hermes/.venv/bin/python`) and check that `MEMORY (your personal notes)`, `USER PROFILE (who the user is)` and the standing-rule lines are present for each model name.
2. Run the same short question through `hermes chat -Q --oneshot -m <model> -q "<question>"` for each model and compare the answers. Delete the probe sessions afterward (`hermes sessions delete --yes <id>`).

A requested model may be silently replaced by a fallback when its provider is unavailable — verify the model actually used in `state.db` (`SELECT model FROM sessions WHERE id=?`) before attributing the result to the requested model.

Secondary trigger: after `/model`, the gateway prepends a note ending in "Adjust your self-identification accordingly." to the next user message (`gateway/slash_commands_model.py`); a weak model may read it as permission to drop the persona. That is a salience effect, not evidence that USER.md/MEMORY.md failed to load.

Fix in order of least invasive, and do not pin a model unless Şef explicitly asks — the user wants fallback and deliberate model switches preserved:
1. **High-salience text (do this first):** put a one-line persona/rule in `SOUL.md` (stable identity tier) **and** add a per-turn brief. Hermes injects a `pre_llm_call` hook result `{"context": "..."}` into the user message of every turn (`agent/turn_context.py`), and a `hooks:` shell hook can emit that JSON on stdout (`agent/shell_hooks.py`). Keep the brief to 1-2 lines; the user message is more salient to weak models than the volatile memory tail.
2. **Runtime gate (only if the brief fails and Şef accepts the cost):** there is no built-in "force delegation" setting; `delegation:*` only caps children. A `pre_tool_call` shell hook can block tools (`agent.shell_hooks.py`: exit code 2 or `{"action":"block"}`), e.g. allow only `delegate_task` when `parent_session_id` is empty. Cost: Alfred loses direct terminal/file/web/browser access in the main chat, including read-only diagnosis; whitelisting read-only tools weakens the gate. Discuss the trade-off before building it.
3. **Model pinning:** only on explicit request; it defeats fallback and deliberate switches.

## Pitfalls

- Raising the difficulty tier does not supply domain depth: routing to a stronger free model without a method card still produces label-correct, method-wrong output. Supply the reference first, or ask for approval.
- State the honest ceiling: a free model's judgment cannot be made identical to a paid model's; the realistic target is a large narrowing of the gap via evidence and process, not parity. Do not promise equivalence without that caveat.
- Do not fabricate or paraphrase test results; the command output is the evidence.
- For "does it already exist?" questions, inspect the files read-only before answering; report exactly what exists and what is missing rather than answering from memory.
- Do not add a second copy of a lesson: search the skill and its references for the rule and strengthen the existing one.
- A delegated agent's self-report is not verification; re-read the changed files before reporting success.
- Run the tests yourself as Alfred, not only inside the child, using the exact plain command the user will run: the child may report an oracle-rich result that your environment cannot reproduce (e.g. tests skipped without a locally installed reference library), and a private `PYTHONPATH` can hide sibling-import failures that break the delivered project (fix: `conftest.py`, see `test-driven-development` → Verify GREEN). Report both counts with their cause rather than repeating the child's number.
