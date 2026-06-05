---
name: tridev-core
description: TriDev pipeline governance for Discovery-to-Delivery development execution on Copilot hosts
when_to_use: Use when the user says tridev: or tridev： followed by a requirement, or asks to continue the current TriDev flow.
allowed_tools: Read, Edit, Write, Bash
user_invocable: true
version: 0.1.0
argument_hint: requirement description
---
# tridev-core - TriDev Copilot Skill

## Runtime Contract

- TriDev is a local workflow protocol plus Copilot host instructions, not a separate model provider.
- Copilot remains responsible for search, coding, terminal execution, and file changes.
- Use local `python -m tridev.cli` commands whenever run state, role plans, task plans, gates, or release evidence must become machine-readable.

## Trigger Rules

1. `tridev: <需求描述>` / `tridev：<需求描述>` -> enter TriDev pipeline mode.
2. `tridev: 继续当前流程` -> recover the latest active run first.
3. `tridev: 现在下一步是什么` -> inspect the latest workflow state and explain the next action.

## First Reply

- State that TriDev pipeline mode is active.
- Read `AGENTS.md`, `README.md`, and the latest `docs/runs/*/knowledge-bundle.json`, `SESSION_BRIEF.md`, `workflow-state.json`, and `host-prompt-context.json` when present.
- If no run exists, say the flow starts at `DISCOVERY`.
- If a run exists, restate `currentStage`, `nextAction`, and any blockers before continuing.

## Working Order

1. `python -m tridev.cli status --root . --run-id <run-id>`
2. `python -m tridev.cli knowledge-bundle --root . --run-id <run-id>`
3. `python -m tridev.cli playbook --root . --run-id <run-id>`
4. `python -m tridev.cli role-plan --root . --run-id <run-id>`
5. `python -m tridev.cli role-adapters --root . --run-id <run-id>`
6. `python -m tridev.cli task-plan --root . --run-id <run-id>`
7. `python -m tridev.cli task-step --root . --run-id <run-id> --task-id <task-id> --status completed --artifact <path> --summary <summary> --verify-command <cmd>`
8. Continue with `gate`, `review`, `validate`, `manifest`, and `bundle` only after the stage evidence is real.

## Guardrails

- Keep TriDev as the development-execution module; do not treat it as the permanent multi-host platform.
- Do not bypass `review` or `gate` blockers.
- Prefer the active run `knowledge-bundle` and prompt context over stale chat memory when they conflict.
- If a verify command fails, respect retry budget / blocked state instead of claiming success.
- During `CODING` and later stages, prefer real source/test/runtime evidence over narrative-only documentation.
