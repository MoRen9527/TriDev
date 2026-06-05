from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .host_registry import DEFAULT_HOST_REGISTRY
from .workflow import SCHEMA_VERSION, support_host_onboard_root_path, support_root_path, support_runs_root_path


def list_supported_hosts() -> tuple[str, ...]:
    return DEFAULT_HOST_REGISTRY.list_host_ids()


def generate_host_usage_profile(root: str | Path, *, host_id: str) -> Path:
    root_path = Path(root).resolve()
    payload = build_host_usage_profile(root_path, host_id=host_id)
    output_dir = _host_output_dir(root_path)
    json_file = output_dir / f"{host_id}-usage-profile.json"
    markdown_file = output_dir / f"{host_id}-usage-profile.md"
    _write_json(json_file, payload)
    markdown_file.write_text(_host_usage_profile_markdown(payload), encoding="utf-8")
    return markdown_file


def generate_host_runtime_probe(root: str | Path, *, host_id: str) -> Path:
    root_path = Path(root).resolve()
    payload = build_host_runtime_probe(root_path, host_id=host_id)
    output_dir = _host_output_dir(root_path)
    json_file = output_dir / f"{host_id}-runtime-probe.json"
    markdown_file = output_dir / f"{host_id}-runtime-probe.md"
    _write_json(json_file, payload)
    markdown_file.write_text(_host_runtime_probe_markdown(payload), encoding="utf-8")
    return markdown_file


def build_host_usage_profile(root: str | Path, *, host_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    definition = DEFAULT_HOST_REGISTRY.require(host_id)
    latest_run = _latest_run_context(root_path)
    support_root = support_root_path(root_path)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "hostId": definition.hostId,
        "displayName": definition.displayName,
        "protocolMode": definition.protocolMode,
        "protocolSummary": definition.protocolSummary,
        "maturityTier": definition.maturityTier,
        "supportsSlash": definition.supportsSlash,
        "primaryTrigger": definition.primaryTrigger,
        "fallbackTriggers": list(definition.fallbackTriggers),
        "resumePrompt": definition.resumePrompt,
        "officialSurfaces": list(definition.officialSurfaces),
        "runtimeArtifacts": list(definition.runtimeArtifacts),
        "supportRoot": str(support_root),
        "firstResponseContract": [
            "明确说明 TriDev pipeline mode 已激活，而不是普通聊天模式。",
            "先读取 AGENTS.md、README.md，以及相关 run 的 knowledge-bundle.json / SESSION_BRIEF.md / workflow-state.json。",
            "如果没有活动 run，明确当前从 DISCOVERY 开始，并说明十阶段顺序。",
            "如果存在活动 run，先复述当前阶段、nextAction 和 gate / review 约束，再继续执行。",
        ],
        "workingAgreement": [
            "研究、编码、调试、改文件继续使用宿主原生能力。",
            "run 状态、playbook、role adapter、task-plan、gate、review 和 bundle 通过 `python -m tridev.cli` 落盘。",
            "进入 tracked execution 前，先读取 knowledge bundle 和 prompt context，而不是只依赖会话记忆。",
            "进入 CODING 及之后阶段时，优先留下真实源码、测试、部署或运行证据，而不是只写叙述文档。",
        ],
        "recommendedCommands": [
            "python -m tridev.cli status --root . --run-id <run-id>",
            "python -m tridev.cli knowledge-bundle --root . --run-id <run-id>",
            "python -m tridev.cli playbook --root . --run-id <run-id>",
            "python -m tridev.cli role-plan --root . --run-id <run-id>",
            "python -m tridev.cli role-adapters --root . --run-id <run-id>",
            "python -m tridev.cli task-plan --root . --run-id <run-id>",
            "python -m tridev.cli task-step --root . --run-id <run-id> --task-id <task-id> --status completed --artifact <path> --summary <summary>",
        ],
        "smokePrompts": [
            definition.primaryTrigger.replace("<需求描述>", "为当前仓库进入 TriDev 开发流程"),
            definition.resumePrompt,
            "tridev: 现在下一步是什么",
        ],
        "latestRun": latest_run,
        "generatedAt": _utc_now(),
    }


def build_host_runtime_probe(root: str | Path, *, host_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    definition = DEFAULT_HOST_REGISTRY.require(host_id)
    latest_run = _latest_run_context(root_path)
    support_root = support_root_path(root_path)
    install_checks = {
        "agentsFilePresent": (root_path / "AGENTS.md").exists(),
        "copilotInstructionsPresent": (root_path / ".github" / "copilot-instructions.md").exists(),
        "skillPresent": (root_path / ".github" / "skills" / "tridev-core" / "SKILL.md").exists(),
        "agentPresent": (root_path / ".github" / "agents" / "tridev.agent.md").exists(),
    }
    surface_checks = {
        "protocolModeDeclared": bool(definition.protocolMode),
        "primaryTriggerDeclared": bool(definition.primaryTrigger),
        "resumePromptDeclared": bool(definition.resumePrompt),
        "officialSurfacesDeclared": bool(definition.officialSurfaces),
        "runtimeArtifactsDeclared": bool(definition.runtimeArtifacts),
    }
    runtime_checks = {
        "latestRunPresent": latest_run["exists"],
        "workflowStatePresent": latest_run["workflowStatePresent"],
        "sessionBriefPresent": latest_run["sessionBriefPresent"],
        "knowledgeBundlePresent": latest_run["knowledgeBundlePresent"],
        "promptContextPresent": latest_run["promptContextPresent"],
        "machinePlaybookPresent": latest_run["machinePlaybookPresent"],
        "roleAdaptersPresent": latest_run["roleAdaptersPresent"],
        "taskPlanPresent": latest_run["taskPlanPresent"],
    }
    blockers: list[str] = []
    if not install_checks["agentsFilePresent"]:
        blockers.append("AGENTS.md 缺失，Copilot 无法读取 TriDev 仓库主合同。")
    if not install_checks["copilotInstructionsPresent"]:
        blockers.append(".github/copilot-instructions.md 缺失，Copilot 宿主入口未落地。")
    if not install_checks["skillPresent"]:
        blockers.append(".github/skills/tridev-core/SKILL.md 缺失，Copilot skill 面未落地。")
    if not install_checks["agentPresent"]:
        blockers.append(".github/agents/tridev.agent.md 缺失，模块内代码/文档维护 agent 面未落地。")
    if not all(surface_checks.values()):
        blockers.append("Host registry surface contract 不完整。")
    if not runtime_checks["latestRunPresent"]:
        blockers.append("当前没有活动 run，无法验证宿主继续当前流程能力。")
    else:
        if not runtime_checks["workflowStatePresent"]:
            blockers.append("活动 run 缺少 workflow-state.json。")
        if not runtime_checks["sessionBriefPresent"]:
            blockers.append("活动 run 缺少 SESSION_BRIEF.md。")
        if not runtime_checks["knowledgeBundlePresent"]:
            blockers.append("活动 run 缺少 knowledge-bundle.json。")
        if not runtime_checks["promptContextPresent"]:
            blockers.append("活动 run 缺少 host-prompt-context.json。")
        if not runtime_checks["machinePlaybookPresent"]:
            blockers.append("活动 run 缺少 machine-playbook.json。")
        if not runtime_checks["roleAdaptersPresent"]:
            blockers.append("活动 run 缺少 role-adapters.json。")
        if not runtime_checks["taskPlanPresent"]:
            blockers.append("活动 run 缺少 coding-task-plan.json。")
    install_status = _status_from_checks(install_checks)
    surface_status = _status_from_checks(surface_checks)
    runtime_status = _runtime_status_from_checks(runtime_checks)
    if install_status == "failed" or surface_status == "failed":
        status = "failed"
        summary = f"{definition.displayName} 宿主 surface 尚未完整安装。"
    elif runtime_status == "pending":
        status = "pending"
        summary = f"{definition.displayName} 宿主 surface 已安装，但尚无活动 run 可做恢复验证。"
    elif runtime_status == "failed":
        status = "failed"
        summary = f"{definition.displayName} 宿主连续性证据不完整。"
    else:
        status = "passed"
        summary = f"{definition.displayName} 宿主 surface 与活动 run 连续性证据均已就绪。"
    next_actions = _probe_next_actions(root_path, host_id=host_id, latest_run=latest_run, status=status)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "hostId": definition.hostId,
        "displayName": definition.displayName,
        "maturityTier": definition.maturityTier,
        "status": status,
        "installStatus": install_status,
        "surfaceStatus": surface_status,
        "runtimeStatus": runtime_status,
        "parityScore": _parity_score(install_checks, surface_checks, runtime_checks),
        "summary": summary,
        "supportRoot": str(support_root),
        "checks": {
            "install": install_checks,
            "surface": surface_checks,
            "runtime": runtime_checks,
        },
        "blockers": blockers,
        "nextActions": next_actions,
        "primaryTrigger": definition.primaryTrigger,
        "resumePrompt": definition.resumePrompt,
        "latestRun": latest_run,
        "generatedAt": _utc_now(),
    }


def _probe_next_actions(root: Path, *, host_id: str, latest_run: dict[str, Any], status: str) -> list[str]:
    if status == "failed" and not latest_run["exists"]:
        return [
            "补齐 AGENTS.md、.github/copilot-instructions.md、.github/skills/tridev-core/SKILL.md、.github/agents/tridev.agent.md。",
            "python -m tridev.cli start --root . --run-id <run-id> --task <task>",
            "python -m tridev.cli host-probe --root . --host " + host_id,
        ]
    if status == "pending":
        return [
            "python -m tridev.cli start --root . --run-id <run-id> --task <task>",
            "在 Copilot 会话中输入 `tridev: 继续当前流程`。",
        ]
    if latest_run["exists"]:
        return [
            f"python -m tridev.cli status --root . --run-id {latest_run['runId']}",
            "在 Copilot 会话中输入 `tridev: 继续当前流程`。",
        ]
    return []


def _latest_run_context(root: Path) -> dict[str, Any]:
    runs_dir = support_runs_root_path(root)
    run_dirs = [
        path
        for path in runs_dir.iterdir()
        if path.is_dir() and (path / "run-metadata.json").exists()
    ] if runs_dir.exists() else []
    if not run_dirs:
        return {
            "exists": False,
            "runId": "",
            "currentStage": "",
            "nextAction": "",
            "workflowStatePresent": False,
            "sessionBriefPresent": False,
            "knowledgeBundlePresent": False,
            "promptContextPresent": False,
            "machinePlaybookPresent": False,
            "roleAdaptersPresent": False,
            "taskPlanPresent": False,
        }
    latest_run_dir = max(run_dirs, key=lambda item: (item / "run-metadata.json").stat().st_mtime)
    metadata = _read_json(latest_run_dir / "run-metadata.json")
    workflow_state_file = latest_run_dir / "workflow-state.json"
    workflow_state = _read_json(workflow_state_file) if workflow_state_file.exists() else {}
    return {
        "exists": True,
        "runId": str(metadata.get("runId", latest_run_dir.name)).strip(),
        "currentStage": str(workflow_state.get("currentStage", metadata.get("currentStage", ""))).strip(),
        "nextAction": str(workflow_state.get("nextAction", "")).strip(),
        "workflowStatePresent": workflow_state_file.exists(),
        "sessionBriefPresent": (latest_run_dir / "SESSION_BRIEF.md").exists(),
        "knowledgeBundlePresent": (latest_run_dir / "knowledge-bundle.json").exists(),
        "promptContextPresent": (latest_run_dir / "host-prompt-context.json").exists(),
        "machinePlaybookPresent": (latest_run_dir / "machine-playbook.json").exists(),
        "roleAdaptersPresent": (latest_run_dir / "role-adapters.json").exists(),
        "taskPlanPresent": (latest_run_dir / "coding-task-plan.json").exists(),
    }


def _host_output_dir(root: Path) -> Path:
    path = support_host_onboard_root_path(root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _host_usage_profile_markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"# TriDev Host Usage Profile - {payload.get('hostId', '')}",
        "",
        f"- displayName: {payload.get('displayName', '')}",
        f"- protocolMode: {payload.get('protocolMode', '')}",
        f"- maturityTier: {payload.get('maturityTier', '')}",
        f"- primaryTrigger: {payload.get('primaryTrigger', '')}",
        f"- resumePrompt: {payload.get('resumePrompt', '')}",
        "",
        "## Official Surfaces",
    ]
    for item in payload.get("officialSurfaces", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Runtime Artifacts"])
    for item in payload.get("runtimeArtifacts", []):
        lines.append(f"- {item}")
    lines.extend(["", "## First Response Contract"])
    for item in payload.get("firstResponseContract", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Working Agreement"])
    for item in payload.get("workingAgreement", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Recommended Commands"])
    for item in payload.get("recommendedCommands", []):
        lines.append(f"- `{item}`")
    lines.extend(["", "## Smoke Prompts"])
    for item in payload.get("smokePrompts", []):
        lines.append(f"- `{item}`")
    latest_run = payload.get("latestRun", {})
    if isinstance(latest_run, dict) and latest_run.get("exists"):
        lines.extend(
            [
                "",
                "## Latest Run",
                f"- runId: {latest_run.get('runId', '')}",
                f"- currentStage: {latest_run.get('currentStage', '')}",
                f"- nextAction: {latest_run.get('nextAction', '')}",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def _host_runtime_probe_markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"# TriDev Host Runtime Probe - {payload.get('hostId', '')}",
        "",
        f"- displayName: {payload.get('displayName', '')}",
        f"- maturityTier: {payload.get('maturityTier', '')}",
        f"- status: {payload.get('status', '')}",
        f"- installStatus: {payload.get('installStatus', '')}",
        f"- surfaceStatus: {payload.get('surfaceStatus', '')}",
        f"- runtimeStatus: {payload.get('runtimeStatus', '')}",
        f"- parityScore: {payload.get('parityScore', 0)}",
        f"- summary: {payload.get('summary', '')}",
        f"- primaryTrigger: {payload.get('primaryTrigger', '')}",
        f"- resumePrompt: {payload.get('resumePrompt', '')}",
        "",
        "## Checks",
    ]
    checks = payload.get("checks", {})
    if isinstance(checks, dict):
        for group, values in checks.items():
            lines.append(f"- {group}:")
            if not isinstance(values, dict):
                lines.append(f"  - {values}")
                continue
            for key, value in values.items():
                lines.append(f"  - {key}: {value}")
    blockers = payload.get("blockers", [])
    if blockers:
        lines.extend(["", "## Blockers"])
        for item in blockers:
            lines.append(f"- {item}")
    next_actions = payload.get("nextActions", [])
    if next_actions:
        lines.extend(["", "## Next Actions"])
        for item in next_actions:
            lines.append(f"- {item}")
    latest_run = payload.get("latestRun", {})
    if isinstance(latest_run, dict) and latest_run.get("exists"):
        lines.extend(
            [
                "",
                "## Latest Run",
                f"- runId: {latest_run.get('runId', '')}",
                f"- currentStage: {latest_run.get('currentStage', '')}",
                f"- nextAction: {latest_run.get('nextAction', '')}",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def _utc_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


def _status_from_checks(checks: dict[str, bool]) -> str:
    return "passed" if all(checks.values()) else "failed"


def _runtime_status_from_checks(checks: dict[str, bool]) -> str:
    if not checks.get("latestRunPresent", False):
        return "pending"
    return "passed" if all(checks.values()) else "failed"


def _parity_score(*groups: dict[str, bool]) -> int:
    values = [value for group in groups for value in group.values()]
    if not values:
        return 0
    return int((sum(1 for value in values if value) / len(values)) * 100)
