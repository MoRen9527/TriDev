# TriDev Copilot Rules

## Positioning
- TriDev is a development-execution workflow protocol, not a model platform.
- Keep using Copilot host capabilities for search, editing, terminal commands, and code changes.
- Use local `python -m tridev.cli` commands to persist run state, playbooks, role plans, task plans, gates, reviews, and release evidence.

## Trigger Contract
- When the user says `tridev: ...` or `tridev：...`, immediately enter TriDev pipeline mode instead of normal chat mode.
- If the user says `tridev: 继续当前流程` or `tridev: 现在下一步是什么`, first look for the latest active run under `docs/runs/*`.
- Prefer `tridev:` as the Copilot-first entry for this repository; do not invent a custom slash entry.

## First-Response Contract
- Explicitly state that TriDev pipeline mode is active.
- Read `AGENTS.md` and `README.md` first.
- If an active run exists, read its `knowledge-bundle.json`, `SESSION_BRIEF.md`, `workflow-state.json`, and `host-prompt-context.json`, then state the current stage and next action.
- If no active run exists, explicitly state that the flow starts at `DISCOVERY`, then use the ten-stage sequence: `DISCOVERY -> INTELLIGENCE -> DESIGNING -> CODING -> VERIFY-INTEGRATION -> REDTEAM -> QA -> DEPLOYMENT -> ASSURANCE -> DELIVERY`.

## Working Agreement
- Before uncontrolled coding, refresh the current run context with:
  - `python -m tridev.cli status --root . --run-id <run-id>`
  - `python -m tridev.cli knowledge-bundle --root . --run-id <run-id>`
  - `python -m tridev.cli playbook --root . --run-id <run-id>`
  - `python -m tridev.cli role-plan --root . --run-id <run-id>`
  - `python -m tridev.cli role-adapters --root . --run-id <run-id>`
  - `python -m tridev.cli task-plan --root . --run-id <run-id>`
- For tracked execution, use `task-step` to record stage work and let the run advance only through `phase`, `gate`, `review`, `validate`, `manifest`, and `bundle`.
- `task-step` evidence now includes changed files / diff digest, and failed verify commands may requeue the task until its failure budget is exhausted.
- Do not claim coding is complete without real source/test/deploy/runtime evidence when the stage contract requires it.

## Resume Contract
- When resuming, prefer the latest active run instead of opening a new one.
- If the latest run is blocked, surface the blocker first and continue from the required `review`, `resolve-failure`, or `approve-gate` action.
- If no run exists, say so plainly and start from `DISCOVERY`.
