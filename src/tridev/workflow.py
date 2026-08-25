from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Literal, cast

TRIDEV_STAGE_CHAIN: tuple[str, ...] = (
    "DISCOVERY",
    "INTELLIGENCE",
    "DESIGNING",
    "CODING",
    "VERIFY-INTEGRATION",
    "REDTEAM",
    "QA",
    "DEPLOYMENT",
    "ASSURANCE",
    "DELIVERY",
)
SCHEMA_VERSION = "1.0"
TRIDEV_CONFIG_FILE = "tridev.config.json"
TRIDEV_SUPPORT_ROOT_NAME = "TriDev-copilot-host-assets"
WORK_MODE_CHOICES: tuple[str, ...] = ("new", "evolve", "variant", "patch", "resume")
REVIEW_STATUS_CHOICES: tuple[str, ...] = ("pending_review", "confirmed", "revision_requested", "clear")
TASK_EXECUTION_STATUSES: tuple[str, ...] = ("pending", "in_progress", "completed", "blocked", "failed", "skipped")

RunStatus = Literal["pending", "running", "blocked", "failed", "completed"]
GateStatus = Literal["pending", "approved", "blocked", "failed", "skipped"]
PhaseStatus = Literal["pending", "running", "blocked", "failed", "completed"]
FailureSeverity = Literal["warning", "blocking", "critical"]

RUN_STATUSES: tuple[RunStatus, ...] = ("pending", "running", "blocked", "failed", "completed")
GATE_STATUSES: tuple[GateStatus, ...] = ("pending", "approved", "blocked", "failed", "skipped")
PHASE_STATUSES: tuple[PhaseStatus, ...] = ("pending", "running", "blocked", "failed", "completed")
FAILURE_SEVERITIES: tuple[FailureSeverity, ...] = ("warning", "blocking", "critical")
ARTIFACT_TYPES: tuple[str, ...] = (
    "generic",
    "reference-evidence",
    "knowledge-bundle",
    "market-report",
    "prd",
    "ops-plan",
    "budget-guard",
    "tech-plan",
    "block-validator-map",
    "implementation",
    "test-report",
    "security-report",
    "deployment-evidence",
    "assurance-report",
    "delivery-evidence",
)
DEFAULT_STAGE_ARTIFACT_TYPES: dict[str, str] = {
    "DISCOVERY": "reference-evidence",
    "INTELLIGENCE": "prd",
    "DESIGNING": "tech-plan",
    "CODING": "implementation",
    "VERIFY-INTEGRATION": "test-report",
    "REDTEAM": "security-report",
    "QA": "test-report",
    "DEPLOYMENT": "deployment-evidence",
    "ASSURANCE": "assurance-report",
    "DELIVERY": "delivery-evidence",
}
DEFAULT_STAGE_BUSINESS_OWNERS: dict[str, str] = {
    "DISCOVERY": "ChiefProductOfficer",
    "INTELLIGENCE": "ChiefProductOfficer",
    "DESIGNING": "ChiefTechnologyOfficer",
    "CODING": "ChiefTechnologyOfficer",
    "VERIFY-INTEGRATION": "ChiefTechnologyOfficer",
    "REDTEAM": "ChiefTechnologyOfficer",
    "QA": "ChiefTechnologyOfficer",
    "DEPLOYMENT": "ChiefTechnologyOfficer",
    "ASSURANCE": "ChiefTechnologyOfficer",
    "DELIVERY": "ChiefProductOfficer",
}
DEFAULT_STAGE_ACTING_OWNERS: dict[str, str] = {
    "DISCOVERY": "ChiefProductOfficer",
    "INTELLIGENCE": "ChiefProductOfficer",
    "DESIGNING": "ChiefTechnologyOfficer",
    "CODING": "ChiefTechnologyOfficer",
    "VERIFY-INTEGRATION": "ChiefTechnologyOfficer",
    "REDTEAM": "ChiefTechnologyOfficer",
    "QA": "ChiefTechnologyOfficer",
    "DEPLOYMENT": "ChiefTechnologyOfficer",
    "ASSURANCE": "ChiefTechnologyOfficer",
    "DELIVERY": "ChiefProductOfficer",
}
DEFAULT_STAGE_MODULE_EXECUTORS: dict[str, str] = {
    stage: "TriDev" for stage in TRIDEV_STAGE_CHAIN
}
DEFAULT_STAGE_GATE_OWNERS: dict[str, str] = {
    "DISCOVERY": "ChiefProductOfficer",
    "INTELLIGENCE": "ChiefProductOfficer",
    "DESIGNING": "ChiefTechnologyOfficer",
    "CODING": "ChiefTechnologyOfficer",
    "VERIFY-INTEGRATION": "ChiefTechnologyOfficer",
    "REDTEAM": "ChiefTechnologyOfficer",
    "QA": "ChiefTechnologyOfficer",
    "DEPLOYMENT": "ChiefTechnologyOfficer",
    "ASSURANCE": "ChiefTechnologyOfficer",
    "DELIVERY": "ChiefProductOfficer",
}
DEFAULT_STAGE_EXECUTION_OWNERS: dict[str, str] = {
    "DISCOVERY": "ChiefProductOfficer",
    "INTELLIGENCE": "ChiefProductOfficer",
    "DESIGNING": "ChiefTechnologyOfficer",
    "CODING": "ChiefTechnologyOfficer",
    "VERIFY-INTEGRATION": "ChiefTechnologyOfficer",
    "REDTEAM": "ChiefTechnologyOfficer",
    "QA": "ChiefTechnologyOfficer",
    "DEPLOYMENT": "ChiefTechnologyOfficer",
    "ASSURANCE": "ChiefTechnologyOfficer",
    "DELIVERY": "ChiefProductOfficer",
}
DEFAULT_STAGE_PARTICIPANTS: dict[str, tuple[str, ...]] = {
    "DISCOVERY": ("CEOChiefOfStaff", "CEO", "CMO", "CTO"),
    "INTELLIGENCE": ("CEOChiefOfStaff", "ChiefMarketingOfficer", "ChiefOperatingOfficer", "ChiefFinancialOfficer", "ChiefTechnologyOfficer"),
    "DESIGNING": ("ChiefProductOfficer", "CEOChiefOfStaff"),
    "CODING": ("ChiefProductOfficer", "CEOChiefOfStaff"),
    "VERIFY-INTEGRATION": ("ChiefProductOfficer", "CEOChiefOfStaff"),
    "REDTEAM": ("CEOChiefOfStaff",),
    "QA": ("ChiefProductOfficer", "CEOChiefOfStaff"),
    "DEPLOYMENT": ("ChiefOperatingOfficer", "ChiefFinancialOfficer", "CEOChiefOfStaff"),
    "ASSURANCE": ("ChiefOperatingOfficer", "ChiefFinancialOfficer", "CEOChiefOfStaff"),
    "DELIVERY": ("CEOChiefOfStaff", "CEO", "ChiefOperatingOfficer", "ChiefFinancialOfficer", "CTO"),
}
DEFAULT_STAGE_REQUIRED_INPUT_ARTIFACTS: dict[str, tuple[str, ...]] = {
    "DISCOVERY": ("reference-evidence",),
    "INTELLIGENCE": ("reference-evidence", "market-report", "ops-plan", "budget-guard"),
    "DESIGNING": ("prd", "market-report", "ops-plan", "budget-guard"),
    "CODING": ("tech-plan",),
    "VERIFY-INTEGRATION": ("implementation",),
    "REDTEAM": ("implementation", "test-report"),
    "QA": ("implementation", "test-report", "security-report"),
    "DEPLOYMENT": ("implementation", "test-report", "security-report"),
    "ASSURANCE": ("deployment-evidence", "test-report"),
    "DELIVERY": ("deployment-evidence", "assurance-report"),
}
DEFAULT_STAGE_OBJECTIVES: dict[str, str] = {
    "DISCOVERY": "沉淀任务意图、上游真源草稿和初始参考证据。",
    "INTELLIGENCE": "把市场、运营、财务与产品输入整理成可消费的结构化项目输入包。",
    "DESIGNING": "把项目输入收口为技术方案、工程边界与实施计划。",
    "CODING": "执行实现与源码产物沉淀。",
    "VERIFY-INTEGRATION": "完成集成验证并输出测试证据。",
    "REDTEAM": "完成红队 / 安全对抗审查并输出整改结论。",
    "QA": "完成质量门禁汇总与放行判断。",
    "DEPLOYMENT": "完成发布演练、部署证据和交付前环境准备。",
    "ASSURANCE": "完成发布后保障观察、恢复验证和运行证明。",
    "DELIVERY": "完成最终交付包、版本快照与对外交付收口。",
}
DEFAULT_STAGE_SUPER_DEV_REFERENCES: dict[str, tuple[str, ...]] = {
    "DISCOVERY": ("research", "baseline"),
    "INTELLIGENCE": ("docs", "docs_confirm", "prd"),
    "DESIGNING": ("architecture", "uiux", "spec"),
    "CODING": ("frontend", "backend"),
    "VERIFY-INTEGRATION": ("quality",),
    "REDTEAM": ("quality",),
    "QA": ("quality", "preview_confirm"),
    "DEPLOYMENT": ("delivery",),
    "ASSURANCE": ("delivery", "rehearsal"),
    "DELIVERY": ("delivery",),
}
DEFAULT_ENGINE_POLICY: dict[str, list[str]] = {
    "autoExecutableActions": ["record-phase-result"],
    "manualApprovalActions": ["approve-gate", "resolve-failure"],
    "manualReleaseActions": ["create-release-bundle"],
}
REVIEW_TYPE_TO_STAGE: dict[str, str] = {
    "baseline": "DISCOVERY",
    "docs": "INTELLIGENCE",
    "architecture": "DESIGNING",
    "preview": "CODING",
    "quality": "QA",
    "resume": "DISCOVERY",
}
REVIEW_TYPE_TO_FILE: dict[str, str] = {
    "baseline": "baseline-confirmation.json",
    "docs": "document-confirmation.json",
    "architecture": "architecture-revision.json",
    "preview": "preview-confirmation.json",
    "quality": "quality-revision.json",
    "resume": "resume-gate.json",
}

_STAGE_ALIASES: dict[str, str] = {
    "baseline": "DISCOVERY",
    "current_state_audit": "DISCOVERY",
    "research": "INTELLIGENCE",
    "discovery": "DISCOVERY",
    "intelligence": "INTELLIGENCE",
    "docs": "INTELLIGENCE",
    "docs_confirm": "INTELLIGENCE",
    "spec": "DESIGNING",
    "design": "DESIGNING",
    "designing": "DESIGNING",
    "frontend": "CODING",
    "backend": "CODING",
    "build_fullstack": "CODING",
    "polish": "CODING",
    "coding": "CODING",
    "verify": "VERIFY-INTEGRATION",
    "verification": "VERIFY-INTEGRATION",
    "verify-integration": "VERIFY-INTEGRATION",
    "verify_integration": "VERIFY-INTEGRATION",
    "integration": "VERIFY-INTEGRATION",
    "redteam": "REDTEAM",
    "red_team": "REDTEAM",
    "quality": "QA",
    "qa": "QA",
    "deployment": "DEPLOYMENT",
    "deploy": "DEPLOYMENT",
    "assurance": "ASSURANCE",
    "delivery": "DELIVERY",
}


@dataclass(frozen=True)
class ReferenceEvidence:
    upstream: str
    referencePath: str
    vendorPath: str
    license: str
    commit: str
    capabilityMapping: list[str] = field(default_factory=list)
    exclusions: list[str] = field(default_factory=list)
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class ArtifactBinding:
    stage: str
    artifactRefs: list[str]
    digest: str
    artifactType: str
    source: str
    generatedAt: str
    changedFiles: list[str] = field(default_factory=list)
    gitDiffDigest: str = ""
    gitDiffStatus: str = ""
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class GateLedgerEntry:
    gateId: str
    stage: str
    status: GateStatus
    approvedBy: str = ""
    approvedAt: str = ""
    artifactDigest: str = ""
    comments: str = ""
    changedFiles: list[str] = field(default_factory=list)
    gitDiffDigest: str = ""
    gitDiffStatus: str = ""
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class PhaseResult:
    stage: str
    status: PhaseStatus
    branchId: str
    artifactRefs: list[str]
    artifactDigest: str
    summary: str
    createdAt: str
    changedFiles: list[str] = field(default_factory=list)
    gitDiffDigest: str = ""
    gitDiffStatus: str = ""
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class FailureRecord:
    failureId: str
    stage: str
    severity: FailureSeverity
    reason: str
    rollbackTo: str
    createdAt: str
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class FailureResolution:
    failureId: str
    resolvedBy: str
    resolution: str
    resumeStage: str
    resolvedAt: str
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class TriDevRunState:
    runId: str
    mode: str
    workMode: str
    currentStage: str
    branchId: str
    status: RunStatus
    task: str
    createdAt: str
    updatedAt: str
    schemaVersion: str = SCHEMA_VERSION


@dataclass(frozen=True)
class StageContract:
    stage: str
    title: str
    businessOwner: str
    actingOwner: str
    executionOwner: str
    moduleExecutor: str
    gateOwner: str
    participantRoles: tuple[str, ...]
    requiredInputArtifacts: tuple[str, ...]
    producedArtifactType: str
    objective: str
    superDevReferenceStages: tuple[str, ...]


class WorkflowGateError(RuntimeError):
    def __init__(self, message: str, *, stage: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.stage = stage
        self.details = details or {}


class ArtifactMissingError(FileNotFoundError):
    pass


def normalize_stage(stage: str) -> str:
    normalized = str(stage).strip().replace(" ", "_").lower()
    canonical = _STAGE_ALIASES.get(normalized, str(stage).strip().upper().replace("_", "-"))
    if canonical not in TRIDEV_STAGE_CHAIN:
        raise ValueError(f"Unknown TriDev stage: {stage}")
    return canonical


def _normalize_work_mode(work_mode: str) -> str:
    normalized = str(work_mode).strip().lower() or "new"
    if normalized not in WORK_MODE_CHOICES:
        raise ValueError(f"Unknown TriDev work mode: {work_mode}")
    return normalized


def _normalize_review_type(review_type: str) -> str:
    normalized = str(review_type).strip().lower()
    if normalized not in REVIEW_TYPE_TO_FILE:
        raise ValueError(f"Unknown TriDev review type: {review_type}")
    return normalized


def _normalize_review_status(status: str) -> str:
    normalized = str(status).strip().lower()
    if normalized not in REVIEW_STATUS_CHOICES:
        raise ValueError(f"Unknown TriDev review status: {status}")
    return normalized


def get_run_status(root: str | Path, *, run_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    state = _sync_super_dev_state(root_path, run_id)
    summary = {
        "runId": run_id,
        "workMode": state["workflowMode"],
        "status": state["workflowStatus"],
        "currentStage": state["currentStage"],
        "nextAction": state["nextAction"],
        "businessOwner": state["businessOwner"],
        "nextOwner": state["nextOwner"],
        "moduleExecutor": state["moduleExecutor"],
        "gateOwner": state["gateOwner"],
        "reviewBlockers": state["reviewBlockers"],
        "recommendedCommand": state["recommendedCommand"],
        "workflowStatePath": state["workflowStatePath"],
        "sessionBriefPath": state["sessionBriefPath"],
        "machinePlaybookPath": state["machinePlaybookPath"],
        "roleWorkPlanPath": state["roleWorkPlanPath"],
        "roleAdaptersPath": state["roleAdaptersPath"],
        "executorBriefPath": state["executorBriefPath"],
        "knowledgeBundlePath": state["knowledgeBundlePath"],
        "promptContextPath": state["promptContextPath"],
        "taskPlanPath": state["taskPlanPath"],
        "taskLedgerPath": state["taskLedgerPath"],
        "openTaskIds": state.get("openTaskIds", []),
        "taskRetrySummary": state.get("taskRetrySummary", []),
    }
    if state.get("activeFailure"):
        summary["activeFailure"] = state["activeFailure"]
    return summary


def resolve_latest_active_run(root: str | Path) -> str:
    root_path = Path(root).resolve()
    index_file = generate_run_index(root_path)
    payload = _read_json(index_file)
    runs = [
        entry
        for entry in payload.get("runs", [])
        if str(entry.get("status", "")).strip() != "completed"
    ]
    if not runs:
        raise FileNotFoundError("No active TriDev run found")

    def _sort_key(entry: dict[str, Any]) -> tuple[datetime, str]:
        updated_at = str(entry.get("updatedAt", "")).strip()
        if updated_at:
            try:
                normalized = updated_at.replace("Z", "+00:00")
                return (datetime.fromisoformat(normalized), str(entry.get("runId", "")))
            except ValueError:
                pass
        return (datetime.min.replace(tzinfo=timezone.utc), str(entry.get("runId", "")))

    runs.sort(key=_sort_key, reverse=True)
    return str(runs[0].get("runId", "")).strip()


def build_run_continue_summary(root: str | Path, *, run_id: str = "") -> dict[str, Any]:
    root_path = Path(root).resolve()
    explicit_run_id = str(run_id).strip()
    resolved_run_id = explicit_run_id or resolve_latest_active_run(root_path)
    resolved_by = "explicit-run-id" if explicit_run_id else "latest-active-run"

    prepared_files = {
        "knowledgeBundlePath": str(generate_knowledge_bundle(root_path, run_id=resolved_run_id)),
        "promptContextPath": str(generate_prompt_context(root_path, run_id=resolved_run_id)),
        "machinePlaybookPath": str(generate_machine_playbook(root_path, run_id=resolved_run_id)),
        "roleWorkPlanPath": str(generate_role_work_plan(root_path, run_id=resolved_run_id)),
        "roleAdaptersPath": str(generate_role_adapters(root_path, run_id=resolved_run_id)),
        "executorBriefPath": str(generate_executor_brief(root_path, run_id=resolved_run_id)),
        "taskPlanPath": str(generate_task_plan(root_path, run_id=resolved_run_id)),
    }
    status = get_run_status(root_path, run_id=resolved_run_id)
    status.update(
        {
            "resolvedRunId": resolved_run_id,
            "resolvedBy": resolved_by,
            "preparedFiles": prepared_files,
        }
    )
    return status


def generate_machine_playbook(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    _sync_super_dev_state(root_path, run_id)
    return _run_dir(root_path, run_id) / "machine-playbook.json"


def generate_role_work_plan(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    config = load_config(root_path)
    payload = _role_work_plan_payload(root_path, run_id, config)
    path = _run_dir(root_path, run_id) / "role-work-plan.json"
    _write_json(path, payload)
    return path


def generate_role_adapters(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    _sync_super_dev_state(root_path, run_id)
    return _run_dir(root_path, run_id) / "role-adapters.json"


def generate_executor_brief(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    workflow_state = _sync_super_dev_state(root_path, run_id)
    payload = _executor_brief_payload(root_path, run_id, workflow_state, load_config(root_path))
    path = _run_dir(root_path, run_id) / "executor-brief.json"
    _write_json(path, payload)
    return path


def generate_prompt_context(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    _sync_super_dev_state(root_path, run_id)
    return _run_dir(root_path, run_id) / "host-prompt-context.json"


def generate_knowledge_bundle(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    _sync_super_dev_state(root_path, run_id)
    return _run_dir(root_path, run_id) / "knowledge-bundle.json"


def generate_task_plan(root: str | Path, *, run_id: str, stage: str = "") -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    config = load_config(root_path)
    workflow_state = _sync_super_dev_state(root_path, run_id)
    payload = _coding_task_plan_payload(
        root_path,
        run_id,
        workflow_state,
        config,
        stage_override=normalize_stage(stage) if str(stage).strip() else "",
    )
    path = _run_dir(root_path, run_id) / "coding-task-plan.json"
    _write_json(path, payload)
    return path


def run_task_executor_step(
    root: str | Path,
    *,
    run_id: str,
    task_id: str,
    status: str,
    artifact_refs: list[str] | None = None,
    summary: str = "",
    stage: str = "",
    notes: str = "",
    verify_commands: list[str] | None = None,
) -> dict[str, Any]:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    normalized_status = _normalize_task_execution_status(status)
    config = load_config(root_path)
    workflow_state = _sync_super_dev_state(root_path, run_id)
    plan = _coding_task_plan_payload(
        root_path,
        run_id,
        workflow_state,
        config,
        stage_override=normalize_stage(stage) if str(stage).strip() else "",
    )
    normalized_stage = str(plan.get("stage", "")).strip()
    if not normalized_stage:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": "",
            "executed": False,
            "blockedReason": "No executable task plan is available for the current workflow state",
            "beforePlan": plan,
            "afterPlan": plan,
            "generatedAt": _utc_now(),
        }
    if normalized_stage != str(workflow_state.get("currentStage", "")).strip():
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "executed": False,
            "blockedReason": "Task execution is only allowed for the current workflow stage",
            "beforePlan": plan,
            "afterPlan": plan,
            "generatedAt": _utc_now(),
        }
    if str(workflow_state.get("nextAction", "")).strip() != "record-phase-result":
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "executed": False,
            "blockedReason": "Task execution is only available while the stage is waiting for record-phase-result",
            "beforePlan": plan,
            "afterPlan": plan,
            "generatedAt": _utc_now(),
        }
    task = _task_plan_task(plan, task_id)
    if task is None:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "executed": False,
            "blockedReason": f"Unknown task id: {task_id}",
            "beforePlan": plan,
            "afterPlan": plan,
            "generatedAt": _utc_now(),
        }
    blocked_reason = _task_transition_block_reason(plan, task, normalized_status)
    refs = artifact_refs or []
    commands = [str(item).strip() for item in (verify_commands or []) if str(item).strip()]
    ledger = _load_task_ledger(root_path, run_id)
    failure_budget = int(task.get("failureBudget", 0) or 0)
    failure_count = _task_failure_count(ledger, normalized_stage, str(task_id).strip())
    if not blocked_reason and normalized_status == "completed" and not refs:
        blocked_reason = "artifact_refs is required for completed task execution"
    if not blocked_reason and normalized_status == "completed" and not str(summary).strip():
        blocked_reason = "summary is required for completed task execution"
    if not blocked_reason and refs:
        blocked_reason = _task_artifact_scope_block_reason(root_path, refs, task)
    change_evidence = _task_artifact_change_evidence(root_path, refs) if not blocked_reason and refs else {
        "changedFiles": [],
        "gitDiffDigest": "",
        "gitDiffStatus": "",
    }
    verify_results = _run_task_verify_commands(root_path, commands) if not blocked_reason and commands else []
    failed_verify = next((item for item in verify_results if int(item.get("exitCode", 0)) != 0), None)
    if not blocked_reason and failed_verify is not None:
        blocked_reason = f"verify command failed: {failed_verify.get('command', '')}"
    if failed_verify is not None:
        next_failure_count = failure_count + 1
        retry_budget_remaining = max(failure_budget - next_failure_count, 0)
        retry_state = "queued" if retry_budget_remaining > 0 else "exhausted"
        retry_entry = {
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "planId": str(plan.get("planId", "")).strip(),
            "status": "pending" if retry_budget_remaining > 0 else "blocked",
            "artifactRefs": list(refs),
            "changedFiles": list(change_evidence.get("changedFiles", [])),
            "gitDiffDigest": str(change_evidence.get("gitDiffDigest", "")).strip(),
            "gitDiffStatus": str(change_evidence.get("gitDiffStatus", "")).strip(),
            "summary": str(summary).strip(),
            "notes": str(notes).strip(),
            "allowedPaths": list(task.get("allowedPaths", [])) if isinstance(task.get("allowedPaths", []), list) else [],
            "failureBudget": failure_budget,
            "failureCount": next_failure_count,
            "retryBudgetRemaining": retry_budget_remaining,
            "retryState": retry_state,
            "lastAttemptStatus": "failed",
            "blockedReason": blocked_reason,
            "verifyCommands": list(commands),
            "verifyResults": verify_results,
            "updatedAt": _utc_now(),
        }
        _append_task_ledger_entry(
            root_path,
            run_id,
            retry_entry,
            event_name="coding_task_retry_queued" if retry_budget_remaining > 0 else "coding_task_retry_exhausted",
        )
        if retry_budget_remaining == 0:
            record_failure(
                root_path,
                run_id=run_id,
                stage=normalized_stage,
                severity="blocking",
                reason=f"Task {task_id} exhausted failure budget: {blocked_reason}",
                rollback_to=normalized_stage,
            )
        after_state = _sync_super_dev_state(root_path, run_id)
        after_plan = _coding_task_plan_payload(root_path, run_id, after_state, config)
        report = {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "executed": False,
            "requeued": retry_budget_remaining > 0,
            "blockedReason": blocked_reason,
            "entry": retry_entry,
            "verifyResults": verify_results,
            "beforePlan": plan,
            "afterPlan": after_plan,
            "generatedAt": _utc_now(),
        }
        _write_json(_run_dir(root_path, run_id) / "coding-task-step-report.json", report)
        return report
    if blocked_reason:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "taskId": str(task_id).strip(),
            "stage": normalized_stage,
            "executed": False,
            "blockedReason": blocked_reason,
            "changedFiles": list(change_evidence.get("changedFiles", [])),
            "gitDiffDigest": str(change_evidence.get("gitDiffDigest", "")).strip(),
            "gitDiffStatus": str(change_evidence.get("gitDiffStatus", "")).strip(),
            "verifyResults": verify_results,
            "beforePlan": plan,
            "afterPlan": plan,
            "generatedAt": _utc_now(),
        }
    task_entry = {
        "taskId": str(task_id).strip(),
        "stage": normalized_stage,
        "planId": str(plan.get("planId", "")).strip(),
        "status": normalized_status,
        "artifactRefs": list(refs),
        "changedFiles": list(change_evidence.get("changedFiles", [])),
        "gitDiffDigest": str(change_evidence.get("gitDiffDigest", "")).strip(),
        "gitDiffStatus": str(change_evidence.get("gitDiffStatus", "")).strip(),
        "summary": str(summary).strip(),
        "notes": str(notes).strip(),
        "allowedPaths": list(task.get("allowedPaths", [])) if isinstance(task.get("allowedPaths", []), list) else [],
        "failureBudget": failure_budget,
        "failureCount": failure_count,
        "retryBudgetRemaining": max(failure_budget - failure_count, 0),
        "retryState": "recovered" if failure_count > 0 else "",
        "lastAttemptStatus": "",
        "blockedReason": "",
        "verifyCommands": list(commands),
        "verifyResults": verify_results,
        "updatedAt": _utc_now(),
    }
    _append_task_ledger_entry(root_path, run_id, task_entry, event_name="coding_task_step_recorded")
    phase_result: dict[str, Any] | None = None
    after_state = _sync_super_dev_state(root_path, run_id)
    after_plan = _coding_task_plan_payload(root_path, run_id, after_state, config)
    if _all_task_plan_tasks_completed(after_plan):
        aggregated_refs = _completed_task_artifact_refs(after_plan)
        phase_summary = _task_plan_completion_summary(after_plan)
        phase = record_phase_result(
            root_path,
            run_id=run_id,
            stage=normalized_stage,
            status="completed",
            artifact_refs=aggregated_refs,
            summary=phase_summary,
            artifact_type=str(_stage_contract(normalized_stage, config).producedArtifactType),
        )
        phase_result = asdict(phase)
        after_state = _sync_super_dev_state(root_path, run_id)
        after_plan = _coding_task_plan_payload(root_path, run_id, after_state, config)
    report = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "taskId": str(task_id).strip(),
        "stage": normalized_stage,
        "executed": True,
        "blockedReason": "",
        "entry": task_entry,
        "changedFiles": list(change_evidence.get("changedFiles", [])),
        "gitDiffDigest": str(change_evidence.get("gitDiffDigest", "")).strip(),
        "gitDiffStatus": str(change_evidence.get("gitDiffStatus", "")).strip(),
        "verifyResults": verify_results,
        "phaseResult": phase_result,
        "beforePlan": plan,
        "afterPlan": after_plan,
        "generatedAt": _utc_now(),
    }
    _write_json(_run_dir(root_path, run_id) / "coding-task-step-report.json", report)
    return report


def record_stage_review(
    root: str | Path,
    *,
    run_id: str,
    review_type: str,
    status: str,
    comment: str = "",
    reviewed_by: str = "",
) -> dict[str, Any]:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    normalized_review_type = _normalize_review_type(review_type)
    normalized_status = _normalize_review_status(status)
    stage = REVIEW_TYPE_TO_STAGE[normalized_review_type]
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "reviewType": normalized_review_type,
        "stage": stage,
        "status": normalized_status,
        "comment": str(comment).strip(),
        "reviewedBy": str(reviewed_by).strip(),
        "updatedAt": _utc_now(),
    }
    with _run_write_lock(root_path, run_id):
        review_file = _review_state_file(root_path, run_id, normalized_review_type)
        _write_json(review_file, payload)
        if normalized_status == "revision_requested":
            _update_run_state(root_path, run_id, current_stage=stage, status="blocked")
        elif normalized_status in {"confirmed", "clear"}:
            metadata = _read_json(_run_dir(root_path, run_id) / "run-metadata.json")
            if str(metadata.get("status", "")).strip() == "blocked" and str(metadata.get("currentStage", "")).strip() == stage:
                _update_run_state(root_path, run_id, current_stage=stage, status="running")
        _append_event(root_path, run_id, "review_state_saved", payload)
    _sync_super_dev_state(root_path, run_id)
    return payload


def create_run(
    root: str | Path,
    *,
    task: str,
    mode: str = "copilot-local",
    work_mode: str = "new",
    branch_id: str = "main",
    run_id: str | None = None,
    reference_evidence: ReferenceEvidence | None = None,
) -> TriDevRunState:
    if not str(task).strip():
        raise ValueError("task is required")
    root_path = Path(root).resolve()
    timestamp = _utc_now()
    normalized_work_mode = _normalize_work_mode(work_mode)
    state = TriDevRunState(
        runId=run_id or _default_run_id(timestamp),
        mode=str(mode).strip() or "copilot-local",
        workMode=normalized_work_mode,
        currentStage="DISCOVERY",
        branchId=str(branch_id).strip() or "main",
        status="pending",
        task=str(task).strip(),
        createdAt=timestamp,
        updatedAt=timestamp,
    )
    run_dir = _run_dir(root_path, state.runId)
    run_dir.mkdir(parents=True, exist_ok=False)
    _write_json(run_dir / "run-metadata.json", asdict(state))
    _write_json(run_dir / "gate-ledger.json", {"schemaVersion": SCHEMA_VERSION, "runId": state.runId, "entries": []})
    _write_json(
        run_dir / "artifact-bindings.json",
        {"schemaVersion": SCHEMA_VERSION, "runId": state.runId, "bindings": []},
    )
    if reference_evidence is not None:
        _write_json(run_dir / "reference-evidence.json", asdict(reference_evidence))
    _append_event(root_path, state.runId, "run_created", asdict(state))
    _sync_super_dev_state(root_path, state.runId)
    return state


def write_default_config(root: str | Path, *, overwrite: bool = False) -> Path:
    root_path = Path(root).resolve()
    config_file = root_path / TRIDEV_CONFIG_FILE
    if config_file.exists() and not overwrite:
        raise FileExistsError(f"TriDev config already exists: {config_file}")
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "defaultMode": "copilot-local",
        "supportRoot": "",
        "stageArtifactTypes": DEFAULT_STAGE_ARTIFACT_TYPES,
        "allowedArtifactTypes": list(ARTIFACT_TYPES),
        "gateOwnerDefaults": DEFAULT_STAGE_GATE_OWNERS,
        "enginePolicy": DEFAULT_ENGINE_POLICY,
    }
    _write_json(config_file, payload)
    return config_file


def load_config(root: str | Path) -> dict[str, Any]:
    config_file = Path(root).resolve() / TRIDEV_CONFIG_FILE
    if not config_file.exists():
        return {
            "schemaVersion": SCHEMA_VERSION,
            "defaultMode": "copilot-local",
            "supportRoot": "",
            "stageArtifactTypes": dict(DEFAULT_STAGE_ARTIFACT_TYPES),
            "allowedArtifactTypes": list(ARTIFACT_TYPES),
            "gateOwnerDefaults": dict(DEFAULT_STAGE_GATE_OWNERS),
            "enginePolicy": {key: list(value) for key, value in DEFAULT_ENGINE_POLICY.items()},
        }
    payload = _read_json(config_file)
    issues: list[dict[str, str]] = []
    _validate_config(payload, issues)
    if issues:
        raise ValueError(f"Invalid TriDev config: {issues}")
    return payload


def record_phase_result(
    root: str | Path,
    *,
    run_id: str,
    stage: str,
    status: str,
    artifact_refs: list[str],
    summary: str,
    branch_id: str = "",
    artifact_type: str = "",
) -> PhaseResult:
    canonical_stage = normalize_stage(stage)
    normalized_status = _normalize_phase_status(status)
    if normalized_status == "completed" and not artifact_refs:
        raise ValueError("artifact_refs is required for completed phase results")

    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    with _run_write_lock(root_path, run_id):
        artifact_digest = ""
        normalized_refs: list[str] = []
        changed_files: list[str] = []
        git_diff_digest = ""
        git_diff_status = ""
        if artifact_refs:
            binding = _bind_artifacts_unlocked(
                root_path,
                run_id=run_id,
                stage=canonical_stage,
                artifact_refs=artifact_refs,
                source="phase-result",
                artifact_type=artifact_type,
            )
            artifact_digest = binding.digest
            normalized_refs = binding.artifactRefs
            changed_files = list(binding.changedFiles)
            git_diff_digest = binding.gitDiffDigest
            git_diff_status = binding.gitDiffStatus

        metadata = _read_json(_run_dir(root_path, run_id) / "run-metadata.json")
        result = PhaseResult(
            stage=canonical_stage,
            status=normalized_status,
            branchId=str(branch_id).strip() or str(metadata.get("branchId", "")).strip() or "main",
            artifactRefs=normalized_refs,
            artifactDigest=artifact_digest,
            summary=str(summary).strip(),
            createdAt=_utc_now(),
            changedFiles=changed_files,
            gitDiffDigest=git_diff_digest,
            gitDiffStatus=git_diff_status,
        )
        phase_file = _phase_result_file(root_path, run_id, canonical_stage)
        if phase_file.exists():
            existing = _phase_result_from_dict(_read_json(phase_file))
            if _same_phase_result(existing, result):
                return existing
            raise WorkflowGateError(
                "Phase result already exists with different content",
                stage=canonical_stage,
                details={"runId": run_id},
            )
        _enforce_phase_result_order(metadata, canonical_stage, run_id)
        _write_json(phase_file, asdict(result))
        _update_run_state(root_path, run_id, current_stage=canonical_stage, status=_run_status_from_phase(result))
        _append_event(root_path, run_id, "phase_result_recorded", asdict(result))
        _sync_super_dev_state(root_path, run_id)
        return result


def bind_artifacts(
    root: str | Path,
    *,
    run_id: str,
    stage: str,
    artifact_refs: list[str],
    source: str = "manual",
    artifact_type: str = "",
) -> ArtifactBinding:
    canonical_stage = normalize_stage(stage)
    if not artifact_refs:
        raise ValueError("artifact_refs is required")

    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    with _run_write_lock(root_path, run_id):
        return _bind_artifacts_unlocked(
            root_path,
            run_id=run_id,
            stage=canonical_stage,
            artifact_refs=artifact_refs,
            source=source,
            artifact_type=artifact_type,
        )


def _bind_artifacts_unlocked(
    root_path: Path,
    *,
    run_id: str,
    stage: str,
    artifact_refs: list[str],
    source: str = "manual",
    artifact_type: str = "",
) -> ArtifactBinding:
    canonical_stage = normalize_stage(stage)
    normalized_artifact_type = _normalize_artifact_type(artifact_type, canonical_stage, root_path)
    resolved = [_resolve_artifact(root_path, item) for item in artifact_refs]
    digest = _artifact_digest(root_path, resolved)
    change_evidence = _artifact_change_evidence(root_path, resolved)
    binding = ArtifactBinding(
        stage=canonical_stage,
        artifactRefs=[_relative_to_root(root_path, item) for item in resolved],
        digest=digest,
        artifactType=normalized_artifact_type,
        source=str(source).strip() or "manual",
        generatedAt=_utc_now(),
        changedFiles=list(change_evidence["changedFiles"]),
        gitDiffDigest=str(change_evidence["gitDiffDigest"]).strip(),
        gitDiffStatus=str(change_evidence["gitDiffStatus"]).strip(),
    )
    artifact_bindings_file = _run_dir(root_path, run_id) / "artifact-bindings.json"
    payload = _read_json(artifact_bindings_file)
    bindings = payload.setdefault("bindings", [])
    if not isinstance(bindings, list):
        raise ValueError("artifact-bindings.json has invalid bindings shape")
    for existing in bindings:
        if not isinstance(existing, dict):
            continue
        if (
            str(existing.get("stage", "")).strip() == binding.stage
            and str(existing.get("source", "")).strip() == binding.source
            and str(existing.get("artifactType", "")).strip() == binding.artifactType
            and str(existing.get("digest", "")).strip() == binding.digest
        ):
            return _artifact_binding_from_dict(existing)
    bindings.append(asdict(binding))
    _write_json(artifact_bindings_file, payload)
    _append_event(root_path, run_id, "artifact_bound", asdict(binding))
    return binding


def record_gate(
    root: str | Path,
    *,
    run_id: str,
    stage: str,
    status: str,
    approved_by: str = "",
    artifact_refs: list[str] | None = None,
    comments: str = "",
    gate_id: str | None = None,
    enforce_order: bool = True,
    artifact_type: str = "",
) -> GateLedgerEntry:
    canonical_stage = normalize_stage(stage)
    normalized_status = _normalize_gate_status(status)
    if normalized_status == "approved" and not str(approved_by).strip():
        raise ValueError("approved_by is required for approved gates")

    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    with _run_write_lock(root_path, run_id):
        if enforce_order and normalized_status == "approved":
            _enforce_gate_order(root_path, run_id, canonical_stage)

        artifact_digest = ""
        changed_files: list[str] = []
        git_diff_digest = ""
        git_diff_status = ""
        if artifact_refs:
            binding = _bind_artifacts_unlocked(
                root_path,
                run_id=run_id,
                stage=canonical_stage,
                artifact_refs=artifact_refs,
                source="gate",
                artifact_type=artifact_type,
            )
            artifact_digest = binding.digest
            changed_files = list(binding.changedFiles)
            git_diff_digest = binding.gitDiffDigest
            git_diff_status = binding.gitDiffStatus
        else:
            artifact_digest = _phase_result_digest(root_path, run_id, canonical_stage)
            stale_reason = _stale_binding_reason(root_path, run_id, canonical_stage, artifact_digest)
            if normalized_status == "approved" and stale_reason:
                raise WorkflowGateError(
                    stale_reason,
                    stage=canonical_stage,
                    details={"runId": run_id},
                )
            binding_evidence = _binding_evidence(root_path, run_id, canonical_stage, artifact_digest)
            changed_files = list(binding_evidence.get("changedFiles", []))
            git_diff_digest = str(binding_evidence.get("gitDiffDigest", "")).strip()
            git_diff_status = str(binding_evidence.get("gitDiffStatus", "")).strip()
        if normalized_status == "approved" and not artifact_digest:
            raise WorkflowGateError(
                "Approved gates require a bound artifact digest",
                stage=canonical_stage,
                details={"runId": run_id},
            )

        # CODING gate: validate block → validator coverage from DESIGNING stage
        if canonical_stage == "CODING" and normalized_status == "approved":
            covered, reason = _validate_block_validator_coverage(root_path, run_id)
            if not covered:
                raise WorkflowGateError(
                    f"CODING gate blocked: {reason}",
                    stage=canonical_stage,
                    details={"runId": run_id, "remediation": "Run 'tridev generate-block-validator-map' or fix missing validators"},
                )

        entry = GateLedgerEntry(
            gateId=gate_id or f"{canonical_stage.lower().replace('-', '_')}-gate",
            stage=canonical_stage,
            status=normalized_status,
            approvedBy=str(approved_by).strip(),
            approvedAt=_utc_now() if normalized_status == "approved" else "",
            artifactDigest=artifact_digest,
            comments=str(comments).strip(),
            changedFiles=changed_files,
            gitDiffDigest=git_diff_digest,
            gitDiffStatus=git_diff_status,
        )
        ledger_file = _run_dir(root_path, run_id) / "gate-ledger.json"
        payload = _read_json(ledger_file)
        entries = payload.setdefault("entries", [])
        if not isinstance(entries, list):
            raise ValueError("gate-ledger.json has invalid entries shape")
        for existing in entries:
            if not isinstance(existing, dict):
                continue
            if str(existing.get("gateId", "")).strip() != entry.gateId:
                continue
            existing_entry = _gate_entry_from_dict(existing)
            if _same_gate_entry(existing_entry, entry):
                return existing_entry
            raise WorkflowGateError(
                "Gate entry already exists with different content",
                stage=canonical_stage,
                details={"runId": run_id, "gateId": entry.gateId},
            )
        entries.append(asdict(entry))
        _write_json(ledger_file, payload)
        _update_run_state(
            root_path,
            run_id,
            current_stage=_current_stage_from_gate(entry),
            status=_status_from_gate(entry),
        )
        _append_event(root_path, run_id, "gate_recorded", asdict(entry))
        _sync_super_dev_state(root_path, run_id)
        return entry


def record_failure(
    root: str | Path,
    *,
    run_id: str,
    stage: str,
    reason: str,
    rollback_to: str = "",
    severity: str = "blocking",
) -> FailureRecord:
    canonical_stage = normalize_stage(stage)
    normalized_severity = _normalize_failure_severity(severity)
    if not str(reason).strip():
        raise ValueError("reason is required")
    rollback_stage = normalize_stage(rollback_to) if str(rollback_to).strip() else canonical_stage
    if TRIDEV_STAGE_CHAIN.index(rollback_stage) > TRIDEV_STAGE_CHAIN.index(canonical_stage):
        raise WorkflowGateError(
            "Failure rollback target cannot be after the failed stage",
            stage=canonical_stage,
            details={"rollbackTo": rollback_stage, "runId": run_id},
        )

    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    with _run_write_lock(root_path, run_id):
        record = FailureRecord(
            failureId=f"{canonical_stage.lower().replace('-', '_')}-{normalized_severity}",
            stage=canonical_stage,
            severity=normalized_severity,
            reason=str(reason).strip(),
            rollbackTo=rollback_stage,
            createdAt=_utc_now(),
        )
        failure_file = _run_dir(root_path, run_id) / "failure-records.json"
        payload = _read_json(failure_file) if failure_file.exists() else {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "records": [],
        }
        records = payload.setdefault("records", [])
        if not isinstance(records, list):
            raise ValueError("failure-records.json has invalid records shape")
        for existing in records:
            if not isinstance(existing, dict):
                continue
            existing_record = _failure_record_from_dict(existing)
            if _same_failure_record(existing_record, record):
                return existing_record
        records.append(asdict(record))
        _write_json(failure_file, payload)
        _update_run_state(
            root_path,
            run_id,
            current_stage=rollback_stage,
            status="failed" if normalized_severity == "critical" else "blocked",
        )
        _append_event(root_path, run_id, "failure_recorded", asdict(record))
        _sync_super_dev_state(root_path, run_id)
        return record


def resolve_failure(
    root: str | Path,
    *,
    run_id: str,
    resolved_by: str,
    resolution: str,
) -> FailureResolution:
    if not str(resolved_by).strip():
        raise ValueError("resolved_by is required")
    if not str(resolution).strip():
        raise ValueError("resolution is required")

    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    with _run_write_lock(root_path, run_id):
        run_dir = _run_dir(root_path, run_id)
        latest_failure = _latest_failure_record(run_dir)
        if latest_failure is None:
            raise WorkflowGateError(
                "Cannot resolve failure because no failure record exists",
                stage="DISCOVERY",
                details={"runId": run_id},
            )
        record = FailureResolution(
            failureId=latest_failure.failureId,
            resolvedBy=str(resolved_by).strip(),
            resolution=str(resolution).strip(),
            resumeStage=latest_failure.rollbackTo,
            resolvedAt=_utc_now(),
        )
        resolution_file = run_dir / "failure-resolutions.json"
        payload = _read_json(resolution_file) if resolution_file.exists() else {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "records": [],
        }
        records = payload.setdefault("records", [])
        if not isinstance(records, list):
            raise ValueError("failure-resolutions.json has invalid records shape")
        for existing in records:
            if not isinstance(existing, dict):
                continue
            existing_record = _failure_resolution_from_dict(existing)
            if _same_failure_resolution(existing_record, record):
                return existing_record
        records.append(asdict(record))
        _write_json(resolution_file, payload)
        _update_run_state(root_path, run_id, current_stage=latest_failure.rollbackTo, status="running")
        _append_event(root_path, run_id, "failure_resolved", asdict(record))
        _sync_super_dev_state(root_path, run_id)
        return record


def resume_run(root: str | Path, *, run_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    ledger = _read_json(run_dir / "gate-ledger.json")
    latest_failure = _latest_failure_record(run_dir)
    if latest_failure and str(metadata.get("status", "")).strip() in {"blocked", "failed"}:
        report = {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "status": metadata.get("status", ""),
            "currentStage": latest_failure.rollbackTo,
            "nextAction": "resolve-failure",
            "activeFailure": asdict(latest_failure),
            "approvedStages": [],
            "missingStages": [stage for stage in TRIDEV_STAGE_CHAIN],
            "generatedAt": _utc_now(),
        }
        _write_json(run_dir / "resume-report.json", report)
        _append_event(
            root_path,
            run_id,
            "run_resumed",
            {"nextAction": "resolve-failure", "currentStage": latest_failure.rollbackTo},
        )
        _sync_super_dev_state(root_path, run_id)
        return report
    approved_stages = {
        str(entry.get("stage", "")).strip()
        for entry in _list_payload_items(ledger, "entries", [])
        if str(entry.get("status", "")).strip() in {"approved", "skipped"}
    }
    next_stage = _first_unapproved_stage(approved_stages)
    if next_stage is None:
        next_action = "create-release-bundle"
        current_stage = "DELIVERY"
    else:
        current_stage = next_stage
        phase_file = _phase_result_file(root_path, run_id, current_stage)
        if phase_file.exists() and str(_read_json(phase_file).get("status", "")).strip() == "completed":
            next_action = "approve-gate"
        else:
            next_action = "record-phase-result"
    report = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "status": metadata.get("status", ""),
        "currentStage": current_stage,
        "nextAction": next_action,
        "approvedStages": sorted(approved_stages, key=TRIDEV_STAGE_CHAIN.index),
        "missingStages": [stage for stage in TRIDEV_STAGE_CHAIN if stage not in approved_stages],
        "generatedAt": _utc_now(),
    }
    _write_json(run_dir / "resume-report.json", report)
    _append_event(root_path, run_id, "run_resumed", {"nextAction": next_action, "currentStage": current_stage})
    _sync_super_dev_state(root_path, run_id)
    return report


def validate_run(root: str | Path, *, run_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    ledger = _read_json(run_dir / "gate-ledger.json")
    bindings = _read_json(run_dir / "artifact-bindings.json")
    failures = _read_json(run_dir / "failure-records.json") if (run_dir / "failure-records.json").exists() else {
        "schemaVersion": SCHEMA_VERSION,
        "records": [],
    }
    issues: list[dict[str, str]] = []

    _validate_metadata(metadata, issues)
    _validate_reference_evidence(run_dir, issues)
    binding_digests = _validate_artifact_bindings(root_path, bindings, issues)
    approved_stages: list[str] = []
    for raw_entry in _list_payload_items(ledger, "entries", issues):
        _validate_gate_entry(raw_entry, binding_digests, approved_stages, issues)
    _validate_approved_stage_order(approved_stages, issues)
    _validate_phase_results(root_path, run_id, binding_digests, issues)
    _validate_failure_records(failures, issues)

    report = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "valid": not issues,
        "issueCount": len(issues),
        "issues": issues,
        "generatedAt": _utc_now(),
    }
    _write_json(run_dir / "validation-report.json", report)
    _append_event(root_path, run_id, "run_validated", {"valid": report["valid"], "issueCount": len(issues)})
    return report


def generate_workflow_engine_plan(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    plan = _workflow_engine_plan(root_path, run_id)
    plan_file = _run_dir(root_path, run_id) / "workflow-engine-plan.json"
    _write_json(plan_file, plan)
    _write_engine_state(root_path, run_id, plan)
    _append_event(
        root_path,
        run_id,
        "workflow_engine_plan_generated",
        {"nextAction": plan["nextAction"], "currentStage": plan["currentStage"]},
    )
    return plan_file


def run_workflow_engine_step(
    root: str | Path,
    *,
    run_id: str,
    artifact_refs: list[str] | None = None,
    summary: str = "",
    approved_by: str = "",
    artifact_type: str = "",
    allow_release: bool = False,
    step_id: str = "",
    expected_plan_digest: str = "",
    force_plan: bool = False,
) -> dict[str, Any]:
    root_path = Path(root).resolve()
    _ensure_run_exists(root_path, run_id)
    normalized_step_id = str(step_id).strip() or _default_engine_step_id()
    existing_report = _engine_step_report_by_id(root_path, run_id, normalized_step_id)
    if existing_report is not None:
        return existing_report
    before = _workflow_engine_plan(root_path, run_id)
    action = str(before["nextAction"])
    stage = str(before["currentStage"])
    before_plan_digest = str(before.get("planDigest", "")).strip()
    executed = False
    result: dict[str, Any] = {}
    blocked_reason = ""

    if expected_plan_digest and expected_plan_digest != before_plan_digest and not force_plan:
        blocked_reason = "expected_plan_digest does not match current workflow engine plan"
    elif action == "record-phase-result":
        refs = artifact_refs or []
        if not refs:
            blocked_reason = "artifact_refs is required for record-phase-result"
        elif not str(summary).strip():
            blocked_reason = "summary is required for record-phase-result"
        else:
            # ── Phase CLI Gate (TriTest / TriDeployment) ──
            # Execute before record_phase_result so test/deploy evidence is captured
            # as part of the phase completion payload.
            phase_cli_results: dict[str, Any] | None = None
            _gate_stages = {"VERIFY-INTEGRATION", "REDTEAM", "QA", "DEPLOYMENT"}
            if stage in _gate_stages:
                try:
                    from .phase_cli import run_phase_cli_gate
                    phase_cli_results = run_phase_cli_gate(stage, module_path=str(root_path))
                except Exception as exc:
                    phase_cli_results = {"ok": False, "error": str(exc), "results": []}

            phase = record_phase_result(
                root_path,
                run_id=run_id,
                stage=stage,
                status="completed",
                artifact_refs=refs,
                summary=summary,
                artifact_type=artifact_type,
            )
            executed = True
            result = {"phaseResult": asdict(phase)}
            if phase_cli_results is not None:
                result["phaseCli"] = phase_cli_results
    elif action == "approve-gate":
        if not str(approved_by).strip():
            blocked_reason = "approved_by is required for approve-gate"
        else:
            gate = record_gate(root_path, run_id=run_id, stage=stage, status="approved", approved_by=approved_by)
            executed = True
            result = {"gate": asdict(gate)}
    elif action == "create-release-bundle":
        if not allow_release:
            blocked_reason = "allow_release is required for create-release-bundle"
        else:
            release_file = create_release_bundle(root_path, run_id=run_id)
            executed = True
            result = {"releaseBundle": _relative_to_root(root_path, release_file)}
    elif action == "resolve-failure":
        blocked_reason = "resolve-failure requires resolve_failure with resolved_by and resolution"
    else:
        blocked_reason = f"Unsupported workflow engine action: {action}"

    after = _workflow_engine_plan(root_path, run_id)
    report = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "stepId": normalized_step_id,
        "executed": executed,
        "action": action,
        "stage": stage,
        "executionMode": _engine_execution_mode(load_config(root_path), action),
        "blockedReason": blocked_reason,
        "result": result,
        "before": before,
        "after": after,
        "beforePlanDigest": before_plan_digest,
        "afterPlanDigest": str(after.get("planDigest", "")).strip(),
        "generatedAt": _utc_now(),
    }
    report_file = _run_dir(root_path, run_id) / "workflow-engine-step-report.json"
    _write_json(report_file, report)
    _write_json(_run_dir(root_path, run_id) / "workflow-engine-plan.json", after)
    _append_engine_step_report(root_path, run_id, report)
    _write_engine_state(root_path, run_id, after, last_step_id=normalized_step_id)
    _append_event(
        root_path,
        run_id,
        "workflow_engine_step_evaluated",
        {"action": action, "stage": stage, "executed": executed, "blockedReason": blocked_reason},
    )
    _sync_super_dev_state(root_path, run_id)
    return report


def generate_run_index(root: str | Path) -> Path:
    root_path = Path(root).resolve()
    runs_dir = _support_runs_dir(root_path)
    runs: list[dict[str, Any]] = []
    if runs_dir.exists():
        for run_dir in sorted(path for path in runs_dir.iterdir() if path.is_dir()):
            metadata_file = run_dir / "run-metadata.json"
            if metadata_file.exists():
                runs.append(_run_index_entry(root_path, run_dir))
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "runCount": len(runs),
        "runs": runs,
        "generatedAt": _utc_now(),
    }
    index_file = runs_dir / "index.json"
    _write_json(index_file, payload)
    return index_file


def generate_delivery_manifest(root: str | Path, *, run_id: str, strict: bool = False) -> Path:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    ledger = _read_json(run_dir / "gate-ledger.json")
    bindings = _read_json(run_dir / "artifact-bindings.json")
    validation = validate_run(root_path, run_id=run_id)
    approved_stages = {
        str(entry.get("stage", "")).strip()
        for entry in _list_payload_items(ledger, "entries", [])
        if str(entry.get("status", "")).strip() in {"approved", "skipped"}
    }
    missing_stages = [stage for stage in TRIDEV_STAGE_CHAIN if stage not in approved_stages]
    ready = validation["valid"] and (not strict or not missing_stages)
    manifest = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "task": metadata.get("task", ""),
        "mode": metadata.get("mode", ""),
        "branchId": metadata.get("branchId", ""),
        "readinessStatus": "ready" if ready else ("blocked" if strict else "draft"),
        "strict": strict,
        "missingStages": missing_stages,
        "validation": validation,
        "gateCount": len(_list_payload_items(ledger, "entries", [])),
        "artifactBindingCount": len(_list_payload_items(bindings, "bindings", [])),
        "phaseResults": _load_phase_results(root_path, run_id),
        "generatedAt": _utc_now(),
    }
    manifest_file = run_dir / "delivery-manifest.json"
    _write_json(manifest_file, manifest)
    _append_event(
        root_path,
        run_id,
        "delivery_manifest_generated",
        {"readinessStatus": manifest["readinessStatus"], "strict": strict},
    )
    return manifest_file


def create_release_bundle(root: str | Path, *, run_id: str, strict: bool = True) -> Path:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    manifest_file = generate_delivery_manifest(root_path, run_id=run_id, strict=strict)
    manifest = _read_json(manifest_file)
    if strict and manifest.get("readinessStatus") != "ready":
        raise WorkflowGateError(
            "Cannot create a strict release bundle before delivery manifest is ready",
            stage="DELIVERY",
            details={"runId": run_id, "readinessStatus": str(manifest.get("readinessStatus", ""))},
        )

    summary_file = summarize_run(root_path, run_id=run_id)
    release_file = run_dir / "artifacts" / "release.zip"
    release_file.parent.mkdir(parents=True, exist_ok=True)
    _append_event(
        root_path,
        run_id,
        "release_bundle_created",
        {"path": _relative_to_root(root_path, release_file), "strict": strict},
    )

    with zipfile.ZipFile(release_file, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in _support_files_for_bundle(run_dir, summary_file):
            _zip_write_if_exists(archive, path, f"run/{path.relative_to(run_dir).as_posix()}")
        for artifact in _source_artifacts_for_bundle(root_path, run_id):
            arcname = f"source-artifacts/{_relative_to_root(root_path, artifact).replace('\\', '/')}"
            _zip_write_if_exists(archive, artifact, arcname)
    integrity_file = _write_release_integrity(run_dir, run_id, release_file)
    with zipfile.ZipFile(release_file, "a", compression=zipfile.ZIP_DEFLATED) as archive:
        _zip_write_if_exists(archive, integrity_file, "run/release-file-manifest.json")
    sha_file = run_dir / "artifacts" / "release.sha256"
    sha_file.write_text(f"{_file_sha256(release_file)}  release.zip\n", encoding="utf-8")
    return release_file


def verify_release_bundle(root: str | Path, *, run_id: str) -> dict[str, Any]:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    release_file = run_dir / "artifacts" / "release.zip"
    sha_file = run_dir / "artifacts" / "release.sha256"
    issues: list[dict[str, str]] = []
    if not release_file.exists():
        issues.append({"severity": "error", "code": "missing-release-bundle", "message": str(release_file)})
    if not sha_file.exists():
        issues.append({"severity": "error", "code": "missing-release-sha256", "message": str(sha_file)})
    if issues:
        report = _release_verification_report(run_id, issues)
        _write_json(run_dir / "artifacts" / "release-verification-report.json", report)
        return report

    expected_sha = sha_file.read_text(encoding="utf-8").split()[0].strip()
    actual_sha = _file_sha256(release_file)
    if expected_sha != actual_sha:
        issues.append({"severity": "error", "code": "release-sha256-mismatch", "message": actual_sha})

    with zipfile.ZipFile(release_file) as archive:
        names = set(archive.namelist())
        if "run/release-file-manifest.json" not in names:
            issues.append(
                {
                    "severity": "error",
                    "code": "missing-release-file-manifest",
                    "message": "run/release-file-manifest.json",
                }
            )
        else:
            manifest = json.loads(archive.read("run/release-file-manifest.json").decode("utf-8"))
            for entry in manifest.get("entries", []):
                if not isinstance(entry, dict):
                    issues.append({"severity": "error", "code": "invalid-release-entry", "message": "entry"})
                    continue
                path = str(entry.get("path", "")).strip()
                if path not in names:
                    issues.append({"severity": "error", "code": "missing-release-entry", "message": path})
                    continue
                actual_entry_hash = hashlib.sha256(archive.read(path)).hexdigest()
                if actual_entry_hash != str(entry.get("sha256", "")).strip():
                    issues.append({"severity": "error", "code": "release-entry-sha256-mismatch", "message": path})

    report = _release_verification_report(run_id, issues)
    _write_json(run_dir / "artifacts" / "release-verification-report.json", report)
    _append_event(root_path, run_id, "release_bundle_verified", {"valid": report["valid"], "issueCount": len(issues)})
    return report


def summarize_run(root: str | Path, *, run_id: str) -> Path:
    root_path = Path(root).resolve()
    run_dir = _run_dir(root_path, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    ledger = _read_json(run_dir / "gate-ledger.json")
    bindings = _read_json(run_dir / "artifact-bindings.json")
    evidence_file = run_dir / "reference-evidence.json"
    evidence: dict[str, Any] | None = _read_json(evidence_file) if evidence_file.exists() else None

    lines = [
        f"# TriDev Run Summary - {run_id}",
        "",
        f"- task: {metadata.get('task', '')}",
        f"- mode: {metadata.get('mode', '')}",
        f"- currentStage: {metadata.get('currentStage', '')}",
        f"- status: {metadata.get('status', '')}",
    ]
    if evidence:
        lines.extend(
            [
                f"- upstream: {evidence.get('upstream', '')}",
                f"- referencePath: {evidence.get('referencePath', '')}",
                f"- vendorPath: {evidence.get('vendorPath', '')}",
            ]
        )
    lines.extend(["", "## Gates"])
    for entry in ledger.get("entries", []):
        lines.append(
            f"- {entry.get('stage', '')}: {entry.get('status', '')}"
            f" ({entry.get('gateId', '')})"
        )
    lines.extend(["", "## Phase Results"])
    phase_results_dir = run_dir / "phase-results"
    if phase_results_dir.exists():
        for phase_file in sorted(phase_results_dir.glob("*.json")):
            result = _read_json(phase_file)
            lines.append(
                f"- {result.get('stage', '')}: {result.get('status', '')},"
                f" digest={result.get('artifactDigest', '')}"
            )
    lines.extend(["", "## Artifact Bindings"])
    for binding in bindings.get("bindings", []):
        lines.append(
            f"- {binding.get('stage', '')}: {len(binding.get('artifactRefs', []))} artifact(s),"
            f" digest={binding.get('digest', '')}"
        )

    summary_file = run_dir / "workflow-summary.md"
    summary_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _append_event(root_path, run_id, "summary_generated", {"path": _relative_to_root(root_path, summary_file)})
    return summary_file


def _review_state_dir(root: Path, run_id: str) -> Path:
    return _run_dir(root, run_id) / "review-state"


def _review_state_file(root: Path, run_id: str, review_type: str) -> Path:
    normalized = _normalize_review_type(review_type)
    return _review_state_dir(root, run_id) / REVIEW_TYPE_TO_FILE[normalized]


def _load_review_states(root: Path, run_id: str) -> dict[str, dict[str, Any]]:
    states: dict[str, dict[str, Any]] = {}
    for review_type in REVIEW_TYPE_TO_FILE:
        path = _review_state_file(root, run_id, review_type)
        if path.exists():
            states[review_type] = _read_json(path)
    return states


def _sync_super_dev_state(root: Path, run_id: str) -> dict[str, Any]:
    run_dir = _run_dir(root, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    config = load_config(root)
    resume = _resume_report_without_side_effects(root, run_id)
    current_stage = str(resume.get("currentStage", "")).strip()
    next_action = str(resume.get("nextAction", "")).strip()
    current_contract = _stage_contract(current_stage, config) if current_stage in TRIDEV_STAGE_CHAIN else None
    review_states = _load_review_states(root, run_id)
    review_blockers = _review_blockers(review_states)
    current_step_label = (current_contract.title if current_contract is not None else current_stage) or "TriDev workflow"
    if review_blockers:
        current_step_label = f"{current_step_label} / review"
    state_payload = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "workflowMode": str(metadata.get("workMode", "new")).strip() or "new",
        "workflowStatus": str(metadata.get("status", "")).strip(),
        "currentStage": current_stage,
        "currentStepLabel": current_step_label,
        "nextAction": next_action,
        "businessOwner": current_contract.businessOwner if current_contract is not None else "",
        "nextOwner": current_contract.executionOwner if current_contract is not None else "",
        "actingOwner": current_contract.actingOwner if current_contract is not None else "",
        "moduleExecutor": current_contract.moduleExecutor if current_contract is not None else "",
        "gateOwner": current_contract.gateOwner if current_contract is not None else "",
        "executionMode": _engine_execution_mode(config, next_action),
        "reviewBlockers": review_blockers,
        "reviewStates": review_states,
        "recommendedCommand": _recommended_command(next_action, current_stage, review_blockers),
        "updatedAt": _utc_now(),
    }
    if "activeFailure" in resume:
        state_payload["activeFailure"] = resume["activeFailure"]
    workflow_state_file = run_dir / "workflow-state.json"
    history_dir = run_dir / "workflow-history"
    snapshot_file = history_dir / f"workflow-state-{_snapshot_suffix(state_payload['updatedAt'])}.json"
    latest_file = history_dir / "latest.json"
    machine_playbook_file = run_dir / "machine-playbook.json"
    role_work_plan_file = run_dir / "role-work-plan.json"
    role_adapters_file = run_dir / "role-adapters.json"
    executor_brief_file = run_dir / "executor-brief.json"
    knowledge_bundle_file = run_dir / "knowledge-bundle.json"
    prompt_context_file = run_dir / "host-prompt-context.json"
    task_plan_file = run_dir / "coding-task-plan.json"
    task_ledger_file = run_dir / "coding-task-ledger.json"
    state_payload["workflowStatePath"] = _relative_to_root(root, workflow_state_file)
    state_payload["sessionBriefPath"] = _relative_to_root(root, run_dir / "SESSION_BRIEF.md")
    state_payload["machinePlaybookPath"] = _relative_to_root(root, machine_playbook_file)
    state_payload["roleWorkPlanPath"] = _relative_to_root(root, role_work_plan_file)
    state_payload["roleAdaptersPath"] = _relative_to_root(root, role_adapters_file)
    state_payload["executorBriefPath"] = _relative_to_root(root, executor_brief_file)
    state_payload["knowledgeBundlePath"] = _relative_to_root(root, knowledge_bundle_file)
    state_payload["promptContextPath"] = _relative_to_root(root, prompt_context_file)
    state_payload["taskPlanPath"] = _relative_to_root(root, task_plan_file)
    state_payload["taskLedgerPath"] = _relative_to_root(root, task_ledger_file)
    task_plan_payload = _coding_task_plan_payload(root, run_id, state_payload, config)
    state_payload["openTaskIds"] = _coding_task_plan_open_task_ids(task_plan_payload)
    state_payload["taskRetrySummary"] = _task_retry_summary(task_plan_payload)
    _write_json(workflow_state_file, state_payload)
    _write_json(snapshot_file, state_payload)
    _write_json(latest_file, state_payload)
    session_brief_file = run_dir / "SESSION_BRIEF.md"
    session_brief_file.write_text(_session_brief_markdown(metadata, state_payload), encoding="utf-8")
    _write_json(machine_playbook_file, _machine_playbook_payload(root, run_id, state_payload, config))
    _write_json(role_work_plan_file, _role_work_plan_payload(root, run_id, config))
    _write_json(role_adapters_file, _role_adapters_payload(root, run_id, state_payload, config))
    _write_json(executor_brief_file, _executor_brief_payload(root, run_id, state_payload, config))
    _write_json(knowledge_bundle_file, _knowledge_bundle_payload(root, run_id, state_payload))
    _write_json(prompt_context_file, _host_prompt_context_payload(root, run_id, state_payload, config))
    _write_json(task_plan_file, task_plan_payload)
    if not task_ledger_file.exists():
        _write_json(task_ledger_file, {"schemaVersion": SCHEMA_VERSION, "runId": run_id, "entries": []})
    return state_payload


def _resume_report_without_side_effects(root: Path, run_id: str) -> dict[str, Any]:
    run_dir = _run_dir(root, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    latest_failure = _latest_failure_record(run_dir)
    if latest_failure and str(metadata.get("status", "")).strip() in {"blocked", "failed"}:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "status": metadata.get("status", ""),
            "currentStage": latest_failure.rollbackTo,
            "nextAction": "resolve-failure",
            "activeFailure": asdict(latest_failure),
        }
    ledger = _read_json(run_dir / "gate-ledger.json")
    approved_stages = {
        str(entry.get("stage", "")).strip()
        for entry in _list_payload_items(ledger, "entries", [])
        if str(entry.get("status", "")).strip() in {"approved", "skipped"}
    }
    next_stage = _first_unapproved_stage(approved_stages)
    if next_stage is None:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "status": metadata.get("status", ""),
            "currentStage": "DELIVERY",
            "nextAction": "create-release-bundle",
        }
    phase_file = _phase_result_file(root, run_id, next_stage)
    next_action = "approve-gate" if phase_file.exists() and str(_read_json(phase_file).get("status", "")).strip() == "completed" else "record-phase-result"
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "status": metadata.get("status", ""),
        "currentStage": next_stage,
        "nextAction": next_action,
    }


def _review_blockers(review_states: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    blockers: list[dict[str, str]] = []
    for review_type, payload in review_states.items():
        status = str(payload.get("status", "")).strip()
        if status != "revision_requested":
            continue
        blockers.append(
            {
                "reviewType": review_type,
                "stage": str(payload.get("stage", "")).strip(),
                "status": status,
                "comment": str(payload.get("comment", "")).strip(),
            }
        )
    return blockers


def _role_work_plan_payload(root: Path, run_id: str, config: dict[str, Any]) -> dict[str, Any]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "stages": [
            {
                **stage_entry,
                "roleAssignments": _role_assignments_for_stage(stage_entry),
            }
            for stage_entry in _stage_plan(root, run_id, config)
        ],
        "generatedAt": _utc_now(),
    }


def _role_assignments_for_stage(stage_entry: dict[str, Any]) -> list[dict[str, Any]]:
    stage = str(stage_entry.get("stage", "")).strip()
    required_inputs = [str(item) for item in stage_entry.get("requiredInputArtifacts", []) if str(item).strip()]
    participant_roles = [str(item) for item in stage_entry.get("participantRoles", []) if str(item).strip()]
    assignments = [
        {
            "role": str(stage_entry.get("businessOwner", "")).strip(),
            "responsibility": "business-owner",
            "deliverables": [f"{stage} scope confirmation", f"{stage} success criteria"],
        },
        {
            "role": str(stage_entry.get("actingOwner", "")).strip(),
            "responsibility": "acting-owner",
            "deliverables": [f"{stage} stage package", f"{stage} execution summary"],
        },
        {
            "role": str(stage_entry.get("moduleExecutor", "")).strip(),
            "responsibility": "module-executor",
            "deliverables": [f"{stage} artifact bindings", f"{stage} evidence refs"],
        },
        {
            "role": str(stage_entry.get("gateOwner", "")).strip(),
            "responsibility": "gate-owner",
            "deliverables": [f"{stage} gate decision", f"{stage} review comments"],
        },
    ]
    for participant in participant_roles:
        assignments.append(
            {
                "role": participant,
                "responsibility": "participant",
                "deliverables": [f"{stage} input feedback"],
            }
        )
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for assignment in assignments:
        role = str(assignment.get("role", "")).strip()
        responsibility = str(assignment.get("responsibility", "")).strip()
        if not role:
            continue
        key = (role, responsibility)
        if key in seen:
            continue
        seen.add(key)
        assignment["requiredInputs"] = list(required_inputs)
        deduped.append(assignment)
    return deduped


def _machine_playbook_payload(
    root: Path,
    run_id: str,
    workflow_state: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    stage_plan = _stage_plan(root, run_id, config)
    current_stage = str(workflow_state.get("currentStage", "")).strip()
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "flowVariant": "tridev-super-dev-standard",
        "currentStage": current_stage,
        "currentWorkMode": str(workflow_state.get("workflowMode", "")).strip(),
        "stageMappings": [
            {
                "stage": entry["stage"],
                "title": entry["title"],
                "superDevReferenceStages": list(entry["superDevReferenceStages"]),
            }
            for entry in stage_plan
        ],
        "phaseChain": [
            {
                "key": entry["stage"],
                "title": entry["title"],
                "description": entry["objective"],
            }
            for entry in stage_plan
        ],
        "gates": [
            {
                "key": entry["stage"].lower().replace("-", "_"),
                "title": f"{entry['stage']} gate",
                "required": True,
                "gateOwner": entry["gateOwner"],
                "description": f"Approve {entry['stage']} before advancing to the next stage.",
            }
            for entry in stage_plan
        ],
        "agentTeam": _machine_playbook_agent_team(stage_plan),
        "frameworkPlaybook": {
            "currentStage": current_stage,
            "nextAction": str(workflow_state.get("nextAction", "")).strip(),
            "activeModuleExecutor": str(workflow_state.get("moduleExecutor", "")).strip(),
            "stageObjectives": [
                {
                    "stage": entry["stage"],
                    "objective": entry["objective"],
                    "requiredArtifactType": entry["requiredArtifactType"],
                    "participants": list(entry["participantRoles"]),
                }
                for entry in stage_plan
            ],
        },
        "artifactContracts": [
            {
                "stage": entry["stage"],
                "requiredInputs": list(entry["requiredInputArtifacts"]),
                "producedArtifactType": entry["requiredArtifactType"],
            }
            for entry in stage_plan
        ],
        "reviewContracts": [
            {
                "reviewType": review_type,
                "stage": stage,
                "statusChoices": list(REVIEW_STATUS_CHOICES),
            }
            for review_type, stage in REVIEW_TYPE_TO_STAGE.items()
        ],
        "generatedAt": _utc_now(),
    }


def _machine_playbook_agent_team(stage_plan: list[dict[str, Any]]) -> list[dict[str, str]]:
    role_responsibilities: dict[str, str] = {}
    for entry in stage_plan:
        stage = str(entry.get("stage", "")).strip()
        for role_key, responsibility in (
            ("businessOwner", f"Own {stage} business intent and success criteria."),
            ("actingOwner", f"Drive {stage} execution package and delivery."),
            ("moduleExecutor", f"Execute {stage} work inside TriDev."),
            ("gateOwner", f"Make the explicit gate decision for {stage}."),
        ):
            role = str(entry.get(role_key, "")).strip()
            if role and role not in role_responsibilities:
                role_responsibilities[role] = responsibility
        for participant in entry.get("participantRoles", []):
            role = str(participant).strip()
            if role and role not in role_responsibilities:
                role_responsibilities[role] = f"Provide supporting input to {stage}."
    return [
        {"key": role.lower(), "title": role, "responsibility": responsibility}
        for role, responsibility in role_responsibilities.items()
    ]


def _role_adapters_payload(
    root: Path,
    run_id: str,
    workflow_state: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    stage_plan = _stage_plan(root, run_id, config)
    current_stage = str(workflow_state.get("currentStage", "")).strip()
    stage_adapters = [
        {
            "stage": entry["stage"],
            "adapters": _role_adapters_for_stage(entry),
        }
        for entry in stage_plan
    ]
    current_entry = next((entry for entry in stage_adapters if entry["stage"] == current_stage), {"stage": current_stage, "adapters": []})
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "stage": current_stage,
        "nextAction": str(workflow_state.get("nextAction", "")).strip(),
        "executionMode": str(workflow_state.get("executionMode", "")).strip(),
        "adapters": current_entry["adapters"],
        "stageAdapters": stage_adapters,
        "generatedAt": _utc_now(),
    }


def _role_adapters_for_stage(stage_entry: dict[str, Any]) -> list[dict[str, Any]]:
    stage = str(stage_entry.get("stage", "")).strip()
    required_inputs = [str(item) for item in stage_entry.get("requiredInputArtifacts", []) if str(item).strip()]
    produced_artifact = str(stage_entry.get("requiredArtifactType", "")).strip()
    review_types = [review_type for review_type, mapped_stage in REVIEW_TYPE_TO_STAGE.items() if mapped_stage == stage]
    adapters: list[dict[str, Any]] = []
    for adapter_type, role_key in (
        ("business-owner", "businessOwner"),
        ("acting-owner", "actingOwner"),
        ("module-executor", "moduleExecutor"),
        ("gate-owner", "gateOwner"),
    ):
        role = str(stage_entry.get(role_key, "")).strip()
        if not role:
            continue
        execution_adapter = _adapter_execution_adapter(stage, role, adapter_type, produced_artifact)
        adapters.append(
            {
                "role": role,
                "responsibility": adapter_type,
                "adapterType": adapter_type,
                "requiredInputs": list(required_inputs),
                "producesArtifactTypes": [produced_artifact] if produced_artifact else [],
                "blockedByReviewTypes": list(review_types),
                "recommendedCommand": execution_adapter["shellCommand"],
                "executionAdapter": execution_adapter,
            }
        )
    for participant in stage_entry.get("participantRoles", []):
        role = str(participant).strip()
        if not role:
            continue
        execution_adapter = _adapter_execution_adapter(stage, role, "participant", produced_artifact)
        adapters.append(
            {
                "role": role,
                "responsibility": "participant",
                "adapterType": "participant",
                "requiredInputs": list(required_inputs),
                "producesArtifactTypes": [produced_artifact] if produced_artifact else [],
                "blockedByReviewTypes": list(review_types),
                "recommendedCommand": execution_adapter["shellCommand"],
                "executionAdapter": execution_adapter,
            }
        )
    return adapters


def _adapter_recommended_command(stage: str, adapter_type: str, produced_artifact: str) -> str:
    artifact_arg = f" --artifact-type {produced_artifact}" if produced_artifact else ""
    summary = f'{stage} {produced_artifact or "artifact"} captured'
    if adapter_type == "gate-owner":
        return (
            "python -m tridev.cli gate --root . --run-id <run-id> "
            f"--stage {stage} --status approved --approved-by <role>{artifact_arg}"
        )
    if adapter_type == "module-executor":
        return (
            "python -m tridev.cli task-step --root . --run-id <run-id> "
            f"--task-id <task-id> --status completed --artifact <path> --summary \"{stage} {produced_artifact} captured\""
        )
    if adapter_type in {"business-owner", "acting-owner"}:
        return (
            "python -m tridev.cli phase --root . --run-id <run-id> "
            f"--stage {stage} --status completed --artifact <path>{artifact_arg} --summary \"{summary}\""
        )
    return f"python -m tridev.cli role-plan --root . --run-id <run-id>"


def _adapter_execution_adapter(stage: str, role: str, adapter_type: str, produced_artifact: str) -> dict[str, Any]:
    artifact_arg = ["--artifact-type", produced_artifact] if produced_artifact else []
    summary = f"{stage} {produced_artifact or 'artifact'} captured"
    if adapter_type == "gate-owner":
        return {
            "kind": "tridev-cli",
            "action": "approve-gate",
            "command": "python",
            "module": "tridev.cli",
            "subcommand": "gate",
            "cwd": ".",
            "role": role,
            "args": [
                "--root",
                ".",
                "--run-id",
                "<run-id>",
                "--stage",
                stage,
                "--status",
                "approved",
                "--approved-by",
                role,
                *artifact_arg,
            ],
            "inputTemplates": [],
            "artifactType": produced_artifact,
            "shellCommand": _adapter_recommended_command(stage, adapter_type, produced_artifact),
        }
    if adapter_type == "module-executor":
        return {
            "kind": "tridev-cli",
            "action": "record-task-step",
            "command": "python",
            "module": "tridev.cli",
            "subcommand": "task-step",
            "cwd": ".",
            "role": role,
            "args": [
                "--root",
                ".",
                "--run-id",
                "<run-id>",
                "--task-id",
                "<task-id>",
                "--status",
                "completed",
            ],
            "inputTemplates": [
                {"flag": "--artifact", "placeholder": "<path>", "repeatable": True},
                {"flag": "--summary", "placeholder": summary},
            ],
            "artifactType": produced_artifact,
            "shellCommand": _adapter_recommended_command(stage, adapter_type, produced_artifact),
        }
    if adapter_type in {"business-owner", "acting-owner"}:
        return {
            "kind": "tridev-cli",
            "action": "record-phase-result",
            "command": "python",
            "module": "tridev.cli",
            "subcommand": "phase",
            "cwd": ".",
            "role": role,
            "args": [
                "--root",
                ".",
                "--run-id",
                "<run-id>",
                "--stage",
                stage,
                "--status",
                "completed",
                *artifact_arg,
            ],
            "inputTemplates": [
                {"flag": "--artifact", "placeholder": "<path>", "repeatable": True},
                {"flag": "--summary", "placeholder": summary},
            ],
            "artifactType": produced_artifact,
            "shellCommand": _adapter_recommended_command(stage, adapter_type, produced_artifact),
        }
    return {
        "kind": "tridev-cli",
        "action": "refresh-role-plan",
        "command": "python",
        "module": "tridev.cli",
        "subcommand": "role-plan",
        "cwd": ".",
        "role": role,
        "args": ["--root", ".", "--run-id", "<run-id>"],
        "inputTemplates": [],
        "artifactType": produced_artifact,
        "shellCommand": _adapter_recommended_command(stage, adapter_type, produced_artifact),
    }


def _executor_brief_payload(
    root: Path,
    run_id: str,
    workflow_state: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    stage = str(workflow_state.get("currentStage", "")).strip()
    contract = _stage_contract(stage, config) if stage in TRIDEV_STAGE_CHAIN else None
    action = str(workflow_state.get("nextAction", "")).strip()
    instructions = [
        f"Follow the {stage} stage contract and keep evidence machine-readable.",
        "Do not bypass review blockers; clear revision_requested state before continuing.",
        "Prefer updating real source/test/deploy artifacts over narrative-only docs when execution evidence is required.",
    ]
    if action == "record-phase-result":
        instructions.append("Bind current-stage artifacts and produce a concise stage summary.")
    elif action == "approve-gate":
        instructions.append("Review the completed stage output and record an explicit gate decision.")
    elif action == "resolve-failure":
        instructions.append("Resolve the active failure before resuming stage execution.")
    elif action == "create-release-bundle":
        instructions.append("Generate the release bundle only after the manifest is ready.")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "currentStage": stage,
        "nextAction": action,
        "businessOwner": contract.businessOwner if contract is not None else "",
        "actingOwner": contract.actingOwner if contract is not None else "",
        "moduleExecutor": contract.moduleExecutor if contract is not None else "",
        "gateOwner": contract.gateOwner if contract is not None else "",
        "requiredInputs": _required_inputs_for_action(
            action,
            stage,
            _normalize_artifact_type("", stage, root) if stage in TRIDEV_STAGE_CHAIN else "",
            contract,
        ),
        "reviewBlockers": workflow_state.get("reviewBlockers", []),
        "recommendedCommand": workflow_state.get("recommendedCommand", ""),
        "knowledgeBundlePath": workflow_state.get("knowledgeBundlePath", ""),
        "promptContextPath": workflow_state.get("promptContextPath", ""),
        "taskPlanPath": workflow_state.get("taskPlanPath", ""),
        "taskLedgerPath": workflow_state.get("taskLedgerPath", ""),
        "openTaskIds": _coding_task_plan_open_task_ids(
            _coding_task_plan_payload(root, run_id, workflow_state, config)
        ),
        "taskRetrySummary": workflow_state.get("taskRetrySummary", []),
        "instructions": instructions,
        "generatedAt": _utc_now(),
    }


def _knowledge_bundle_payload(root: Path, run_id: str, workflow_state: dict[str, Any]) -> dict[str, Any]:
    run_dir = _run_dir(root, run_id)
    repository_paths = [
        root / "AGENTS.md",
        root / "README.md",
        root / "docs" / "registry" / "product-state.md",
        root / "docs" / "registry" / "code-state.md",
        root / "docs" / "workflow" / "super-dev-absorption-record.md",
    ]
    run_paths = [
        run_dir / "reference-evidence.json",
        run_dir / "SESSION_BRIEF.md",
        run_dir / "workflow-state.json",
        run_dir / "machine-playbook.json",
        run_dir / "role-adapters.json",
        run_dir / "executor-brief.json",
        run_dir / "coding-task-plan.json",
        run_dir / "host-prompt-context.json",
    ]
    repository_knowledge = [_relative_to_root(root, path) for path in repository_paths if path.exists()]
    run_knowledge = [_relative_to_root(root, path) for path in run_paths if path.exists()]
    read_order = repository_knowledge[:2] + run_knowledge + repository_knowledge[2:]
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "currentStage": str(workflow_state.get("currentStage", "")).strip(),
        "nextAction": str(workflow_state.get("nextAction", "")).strip(),
        "repositoryKnowledge": repository_knowledge,
        "runKnowledge": run_knowledge,
        "readOrder": _dedupe_items(read_order),
        "inheritanceRules": [
            "Read repository contract first, then the active run bundle, before coding or gate work.",
            "Prefer the active run bundle over stale conversation memory when they conflict.",
            "If review blockers or active failure exist, surface them before any new execution step.",
        ],
        "generatedAt": _utc_now(),
    }


def _host_prompt_context_payload(
    root: Path,
    run_id: str,
    workflow_state: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    run_dir = _run_dir(root, run_id)
    evidence_file = run_dir / "reference-evidence.json"
    evidence = _read_json(evidence_file) if evidence_file.exists() else {}
    stage = str(workflow_state.get("currentStage", "")).strip()
    contract = _stage_contract(stage, config) if stage in TRIDEV_STAGE_CHAIN else None
    task_plan = _coding_task_plan_payload(root, run_id, workflow_state, config)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "currentStage": stage,
        "nextAction": str(workflow_state.get("nextAction", "")).strip(),
        "workMode": str(workflow_state.get("workflowMode", "")).strip(),
        "businessOwner": contract.businessOwner if contract is not None else "",
        "actingOwner": contract.actingOwner if contract is not None else "",
        "moduleExecutor": contract.moduleExecutor if contract is not None else "",
        "gateOwner": contract.gateOwner if contract is not None else "",
        "requiredInputs": _required_inputs_for_action(
            str(workflow_state.get("nextAction", "")).strip(),
            stage,
            _normalize_artifact_type("", stage, root) if stage in TRIDEV_STAGE_CHAIN else "",
            contract,
        ),
        "reviewBlockers": workflow_state.get("reviewBlockers", []),
        "activeFailure": workflow_state.get("activeFailure", {}),
        "referenceEvidence": evidence,
        "knowledgeBundlePath": workflow_state.get("knowledgeBundlePath", ""),
        "machinePlaybookPath": workflow_state.get("machinePlaybookPath", ""),
        "roleAdaptersPath": workflow_state.get("roleAdaptersPath", ""),
        "executorBriefPath": workflow_state.get("executorBriefPath", ""),
        "taskPlanPath": workflow_state.get("taskPlanPath", ""),
        "openTaskIds": _coding_task_plan_open_task_ids(task_plan),
        "taskRetrySummary": workflow_state.get("taskRetrySummary", []),
        "knowledgeReadOrder": _knowledge_bundle_payload(root, run_id, workflow_state).get("readOrder", []),
        "recommendedCommand": workflow_state.get("recommendedCommand", ""),
        "hostPrompts": [
            "tridev: 继续当前流程",
            "tridev: 现在下一步是什么",
            "tridev: 按当前 run 继续执行",
        ],
        "generatedAt": _utc_now(),
    }


def _coding_task_plan_payload(
    root: Path,
    run_id: str,
    workflow_state: dict[str, Any],
    config: dict[str, Any],
    *,
    stage_override: str = "",
) -> dict[str, Any]:
    current_stage = normalize_stage(stage_override) if stage_override else str(workflow_state.get("currentStage", "")).strip()
    action = str(workflow_state.get("nextAction", "")).strip()
    if current_stage not in TRIDEV_STAGE_CHAIN:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "stage": "",
            "planId": "",
            "tasks": [],
            "progress": {"total": 0, "completed": 0, "blocked": 0, "failed": 0},
            "executable": False,
            "generatedAt": _utc_now(),
        }
    contract = _stage_contract(current_stage, config)
    ledger = _load_task_ledger(root, run_id)
    status_map = _coding_task_status_map(ledger, current_stage)
    plan_id = f"{run_id}-{current_stage.lower().replace('-', '_')}-plan"
    tasks: list[dict[str, Any]] = []
    for blueprint in _stage_task_blueprints(current_stage, contract):
        latest = status_map.get(blueprint["taskId"], {})
        tasks.append(
            {
                **blueprint,
                "status": str(latest.get("status", "pending")).strip() or "pending",
                "artifactRefs": list(latest.get("artifactRefs", [])) if isinstance(latest.get("artifactRefs", []), list) else [],
                "changedFiles": list(latest.get("changedFiles", [])) if isinstance(latest.get("changedFiles", []), list) else [],
                "gitDiffDigest": str(latest.get("gitDiffDigest", "")).strip(),
                "gitDiffStatus": str(latest.get("gitDiffStatus", "")).strip(),
                "summary": str(latest.get("summary", "")).strip(),
                "notes": str(latest.get("notes", "")).strip(),
                "failureCount": int(latest.get("failureCount", 0) or 0),
                "retryBudgetRemaining": int(latest.get("retryBudgetRemaining", blueprint.get("failureBudget", 0)) or 0),
                "retryState": str(latest.get("retryState", "")).strip(),
                "lastAttemptStatus": str(latest.get("lastAttemptStatus", "")).strip(),
                "blockedReason": str(latest.get("blockedReason", "")).strip(),
                "verifyResults": list(latest.get("verifyResults", [])) if isinstance(latest.get("verifyResults", []), list) else [],
                "updatedAt": str(latest.get("updatedAt", "")).strip(),
            }
        )
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "stage": current_stage,
        "planId": plan_id,
        "nextAction": action,
        "requiredArtifactType": contract.producedArtifactType,
        "executable": current_stage == str(workflow_state.get("currentStage", "")).strip() and action == "record-phase-result",
        "tasks": tasks,
        "progress": _coding_task_progress(tasks),
        "generatedAt": _utc_now(),
    }


def _task_retry_summary(plan: dict[str, Any]) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for task in _list_payload_items(plan, "tasks", []):
        failure_count = int(task.get("failureCount", 0) or 0)
        retry_state = str(task.get("retryState", "")).strip()
        if failure_count <= 0 and not retry_state:
            continue
        summary.append(
            {
                "taskId": str(task.get("taskId", "")).strip(),
                "status": str(task.get("status", "")).strip(),
                "failureCount": failure_count,
                "retryBudgetRemaining": int(task.get("retryBudgetRemaining", 0) or 0),
                "retryState": retry_state,
                "blockedReason": str(task.get("blockedReason", "")).strip(),
            }
        )
    return summary


def _stage_task_blueprints(stage: str, contract: StageContract) -> list[dict[str, Any]]:
    safe_stage = stage.lower().replace("-", "_")
    produced_artifact = contract.producedArtifactType
    if stage == "CODING":
        return [
            {
                "taskId": f"{safe_stage}-scope-source",
                "label": "Scope source changes",
                "description": "Confirm the source, test, and script paths that will be touched for this coding slice.",
                "dependsOn": [],
                "artifactType": produced_artifact,
                "verifyGates": ["tech-plan-aligned", "source-scope-confirmed"],
                "allowedPaths": ["src/**", "tests/**", "scripts/**", "docs/**"],
                "failureBudget": 2,
            },
            {
                "taskId": f"{safe_stage}-implement-source",
                "label": "Implement source changes",
                "description": "Apply the real coding changes and keep the implementation evidence machine-readable.",
                "dependsOn": [f"{safe_stage}-scope-source"],
                "artifactType": produced_artifact,
                "verifyGates": ["implementation-recorded", "real-artifact-bound"],
                "allowedPaths": ["src/**", "tests/**", "scripts/**"],
                "failureBudget": 2,
            },
            {
                "taskId": f"{safe_stage}-capture-evidence",
                "label": "Capture execution evidence",
                "description": "Bind implementation artifacts, summarize the coding slice, and prepare the gate package.",
                "dependsOn": [f"{safe_stage}-implement-source"],
                "artifactType": produced_artifact,
                "verifyGates": ["artifact-binding", "stage-summary"],
                "allowedPaths": ["docs/**", "src/**", "tests/**", "scripts/**"],
                "failureBudget": 1,
            },
        ]
    return [
        {
            "taskId": f"{safe_stage}-prepare-inputs",
            "label": "Prepare stage inputs",
            "description": f"Collect the required upstream inputs for {stage} and verify the stage boundary.",
            "dependsOn": [],
            "artifactType": produced_artifact,
            "verifyGates": list(contract.requiredInputArtifacts),
            "allowedPaths": ["docs/**", "artifacts/**", "src/**", "tests/**", "scripts/**"],
            "failureBudget": 1,
        },
        {
            "taskId": f"{safe_stage}-execute-stage",
            "label": "Execute stage work",
            "description": f"Produce the primary {produced_artifact} output for {stage}.",
            "dependsOn": [f"{safe_stage}-prepare-inputs"],
            "artifactType": produced_artifact,
            "verifyGates": [produced_artifact, "artifact-binding"],
            "allowedPaths": ["docs/**", "artifacts/**", "src/**", "tests/**", "scripts/**"],
            "failureBudget": 2,
        },
        {
            "taskId": f"{safe_stage}-prepare-gate",
            "label": "Prepare gate package",
            "description": f"Summarize {stage} output and assemble the gate package for {contract.gateOwner}.",
            "dependsOn": [f"{safe_stage}-execute-stage"],
            "artifactType": produced_artifact,
            "verifyGates": ["stage-summary", "gate-package"],
            "allowedPaths": ["docs/**", "artifacts/**", "src/**", "tests/**", "scripts/**"],
            "failureBudget": 1,
        },
    ]


def _load_task_ledger(root: Path, run_id: str) -> dict[str, Any]:
    ledger_file = _run_dir(root, run_id) / "coding-task-ledger.json"
    if ledger_file.exists():
        return _read_json(ledger_file)
    return {"schemaVersion": SCHEMA_VERSION, "runId": run_id, "entries": []}


def _coding_task_status_map(ledger: dict[str, Any], stage: str) -> dict[str, dict[str, Any]]:
    status_map: dict[str, dict[str, Any]] = {}
    for entry in _list_payload_items(ledger, "entries", []):
        if str(entry.get("stage", "")).strip() != stage:
            continue
        task_id = str(entry.get("taskId", "")).strip()
        if task_id:
            status_map[task_id] = entry
    return status_map


def _coding_task_progress(tasks: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "total": len(tasks),
        "completed": sum(1 for task in tasks if str(task.get("status", "")).strip() in {"completed", "skipped"}),
        "blocked": sum(1 for task in tasks if str(task.get("status", "")).strip() == "blocked"),
        "failed": sum(1 for task in tasks if str(task.get("status", "")).strip() == "failed"),
    }


def _coding_task_plan_open_task_ids(plan: dict[str, Any]) -> list[str]:
    return [
        str(task.get("taskId", "")).strip()
        for task in _list_payload_items(plan, "tasks", [])
        if str(task.get("status", "")).strip() not in {"completed", "skipped"}
    ]


def _task_plan_task(plan: dict[str, Any], task_id: str) -> dict[str, Any] | None:
    for task in _list_payload_items(plan, "tasks", []):
        if str(task.get("taskId", "")).strip() == str(task_id).strip():
            return task
    return None


def _normalize_task_execution_status(status: str) -> str:
    normalized = str(status).strip().lower()
    if normalized not in TASK_EXECUTION_STATUSES:
        raise ValueError(f"Unknown TriDev task execution status: {status}")
    return normalized


def _task_transition_block_reason(plan: dict[str, Any], task: dict[str, Any], target_status: str) -> str:
    current_status = str(task.get("status", "pending")).strip() or "pending"
    if current_status in {"completed", "skipped"}:
        return f"Task is already {current_status}"
    if target_status in {"in_progress", "completed"}:
        completed = {
            str(item.get("taskId", "")).strip()
            for item in _list_payload_items(plan, "tasks", [])
            if str(item.get("status", "")).strip() in {"completed", "skipped"}
        }
        for dependency in task.get("dependsOn", []):
            if str(dependency).strip() not in completed:
                return f"Task dependency is not completed: {dependency}"
    return ""


def _task_artifact_scope_block_reason(root: Path, artifact_refs: list[str], task: dict[str, Any]) -> str:
    allowed_paths = [
        str(item).strip().replace("\\", "/")
        for item in task.get("allowedPaths", [])
        if str(item).strip()
    ]
    if not allowed_paths:
        return ""
    for artifact_ref in artifact_refs:
        resolved = _resolve_artifact(root, artifact_ref)
        relative = _relative_to_root(root, resolved).replace("\\", "/")
        if any(PurePosixPath(relative).match(pattern) for pattern in allowed_paths):
            continue
        return f"Artifact path is outside the allowed task scope: {relative}"
    return ""


def _task_artifact_change_evidence(root: Path, artifact_refs: list[str]) -> dict[str, Any]:
    if not artifact_refs:
        return {"changedFiles": [], "gitDiffDigest": "", "gitDiffStatus": ""}
    resolved = [_resolve_artifact(root, item) for item in artifact_refs]
    return _artifact_change_evidence(root, resolved)


def _run_task_verify_commands(root: Path, commands: list[str]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for command in commands:
        completed = subprocess.run(
            command,
            cwd=root,
            shell=True,
            capture_output=True,
            text=True,
            check=False,
        )
        results.append(
            {
                "command": command,
                "exitCode": completed.returncode,
                "stdout": completed.stdout[:500],
                "stderr": completed.stderr[:500],
            }
        )
    return results


def _task_failure_count(ledger: dict[str, Any], stage: str, task_id: str) -> int:
    counts = [
        int(entry.get("failureCount", 0) or 0)
        for entry in _list_payload_items(ledger, "entries", [])
        if str(entry.get("stage", "")).strip() == stage and str(entry.get("taskId", "")).strip() == task_id
    ]
    return max(counts, default=0)


def _append_task_ledger_entry(root: Path, run_id: str, entry: dict[str, Any], *, event_name: str) -> None:
    ledger_file = _run_dir(root, run_id) / "coding-task-ledger.json"
    with _run_write_lock(root, run_id):
        ledger = _read_json(ledger_file) if ledger_file.exists() else {
            "schemaVersion": SCHEMA_VERSION,
            "runId": run_id,
            "entries": [],
        }
        entries = ledger.setdefault("entries", [])
        if not isinstance(entries, list):
            raise ValueError("coding-task-ledger.json has invalid entries shape")
        entries.append(entry)
        _write_json(ledger_file, ledger)
        _append_event(root, run_id, event_name, entry)


def _all_task_plan_tasks_completed(plan: dict[str, Any]) -> bool:
    tasks = _list_payload_items(plan, "tasks", [])
    return bool(tasks) and all(str(task.get("status", "")).strip() in {"completed", "skipped"} for task in tasks)


def _completed_task_artifact_refs(plan: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for task in _list_payload_items(plan, "tasks", []):
        if str(task.get("status", "")).strip() not in {"completed", "skipped"}:
            continue
        raw_refs = task.get("artifactRefs", [])
        if not isinstance(raw_refs, list):
            continue
        refs.extend(str(item).strip() for item in raw_refs if str(item).strip())
    return _dedupe_items(refs)


def _task_plan_completion_summary(plan: dict[str, Any]) -> str:
    stage = str(plan.get("stage", "")).strip()
    labels = [
        str(task.get("label", "")).strip()
        for task in _list_payload_items(plan, "tasks", [])
        if str(task.get("status", "")).strip() in {"completed", "skipped"}
    ]
    if labels:
        return f"{stage} tasks completed: {', '.join(labels)}"
    return f"{stage} tasks completed"


def _recommended_command(next_action: str, current_stage: str, review_blockers: list[dict[str, str]]) -> str:
    if review_blockers:
        review_type = str(review_blockers[0].get("reviewType", "")).strip()
        return f"python -m tridev.cli review --root . --run-id <run-id> --type {review_type} --status confirmed --reviewed-by <role>"
    if next_action == "record-phase-result":
        return (
            "python -m tridev.cli engine-step --root . --run-id <run-id> "
            f"--artifact <path> --summary \"{current_stage} completed\" --step-id <step-id>"
        )
    if next_action == "approve-gate":
        return (
            "python -m tridev.cli engine-step --root . --run-id <run-id> "
            "--approved-by <role> --step-id <step-id>"
        )
    if next_action == "resolve-failure":
        return (
            "python -m tridev.cli resolve-failure --root . --run-id <run-id> "
            "--resolved-by <role> --resolution <text>"
        )
    if next_action == "create-release-bundle":
        return "python -m tridev.cli bundle --root . --run-id <run-id>"
    return ""


def _session_brief_markdown(metadata: dict[str, Any], workflow_state: dict[str, Any]) -> str:
    lines = [
        f"# SESSION BRIEF - {metadata.get('runId', '')}",
        "",
        f"- task: {metadata.get('task', '')}",
        f"- workMode: {workflow_state.get('workflowMode', '')}",
        f"- status: {workflow_state.get('workflowStatus', '')}",
        f"- currentStage: {workflow_state.get('currentStage', '')}",
        f"- nextAction: {workflow_state.get('nextAction', '')}",
        f"- nextOwner: {workflow_state.get('nextOwner', '')}",
        f"- gateOwner: {workflow_state.get('gateOwner', '')}",
        f"- knowledgeBundlePath: {workflow_state.get('knowledgeBundlePath', '')}",
        f"- promptContextPath: {workflow_state.get('promptContextPath', '')}",
    ]
    review_blockers = workflow_state.get("reviewBlockers", [])
    if isinstance(review_blockers, list) and review_blockers:
        lines.extend(["", "## Review Blockers"])
        for blocker in review_blockers:
            if not isinstance(blocker, dict):
                continue
            lines.append(
                f"- {blocker.get('reviewType', '')}: {blocker.get('status', '')} {blocker.get('comment', '')}".strip()
            )
    if workflow_state.get("activeFailure"):
        failure = workflow_state["activeFailure"]
        if isinstance(failure, dict):
            lines.extend(
                [
                    "",
                    "## Active Failure",
                    f"- stage: {failure.get('stage', '')}",
                    f"- reason: {failure.get('reason', '')}",
                    f"- rollbackTo: {failure.get('rollbackTo', '')}",
                ]
            )
    retry_summary = workflow_state.get("taskRetrySummary", [])
    if isinstance(retry_summary, list) and retry_summary:
        lines.extend(["", "## Task Retry Summary"])
        for item in retry_summary:
            if not isinstance(item, dict):
                continue
            lines.append(
                "- "
                + f"{item.get('taskId', '')}: failures={item.get('failureCount', 0)} "
                + f"remaining={item.get('retryBudgetRemaining', 0)} "
                + f"state={item.get('retryState', '')} "
                + f"{item.get('blockedReason', '')}".strip()
            )
    lines.extend(["", "## Recommended Command", workflow_state.get("recommendedCommand", "")])
    return "\n".join(lines).rstrip() + "\n"


def _snapshot_suffix(timestamp: str) -> str:
    compact = str(timestamp).replace("-", "").replace(":", "").replace(".", "").replace("+00:00", "Z")
    return compact[:22]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_run_id(timestamp: str) -> str:
    compact = timestamp.replace("-", "").replace(":", "").replace("+00:00", "Z")
    return f"tridev-{compact[:15]}"


def _default_engine_step_id() -> str:
    compact = _utc_now().replace("-", "").replace(":", "").replace(".", "").replace("+00:00", "Z")
    return f"engine-step-{compact[:22]}"


def _run_dir(root: Path, run_id: str) -> Path:
    if not str(run_id).strip():
        raise ValueError("run_id is required")
    return _support_runs_dir(root) / str(run_id).strip()


def _support_root(root: Path) -> Path:
    config = load_config(root)
    configured = str(config.get("supportRoot", "")).strip()
    if configured:
        candidate = Path(configured)
        if not candidate.is_absolute():
            candidate = (root / candidate).resolve()
        return candidate
    candidates = (
        root / TRIDEV_SUPPORT_ROOT_NAME,
        root / "TriMetaverse" / TRIDEV_SUPPORT_ROOT_NAME,
        root.parent / "TriMetaverse" / TRIDEV_SUPPORT_ROOT_NAME,
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return root


def _support_runs_dir(root: Path) -> Path:
    return _support_root(root) / "docs" / "runs"


def support_root_path(root: str | Path) -> Path:
    return _support_root(Path(root).resolve())


# ---------------------------------------------------------------------------
# Block → Validator Mapping (L4 — TriTest validator contract)
# ---------------------------------------------------------------------------

def generate_block_validator_map_template() -> dict[str, Any]:
    """Return the JSON schema for the ``block-validator-map.json`` artifact.

    This artifact is produced during the DESIGNING stage and consumed by the
    CODING gate to ensure every implementation block has a registered validator
    (or an explicit waiver).
    """
    return {
        "$schema": "https://trimetaverse.dev/schemas/block-validator-map-v1.json",
        "description": (
            "Maps each implementation block to its L4 validator. "
            "Blocks without a suitable reusable validator may register a "
            "temporary validator (subject to the 10-cycle lifecycle policy) "
            "or declare a waiver with justification."
        ),
        "blockValidators": [
            {
                "blockId": "<module-or-file-path>",
                "blockDescription": "<human-readable summary>",
                "validatorType": "reusable | temporary | waived",
                "validatorPath": "<path to validator script or test file>",
                "validatorCommand": "<CLI invocation, e.g. tritest validate --target ...>",
                "justification": "<required for temporary/waived>",
                "createdAt": "<ISO-8601>",
                "expiresAfterCycles": 10,
            },
        ],
        "generatedAt": "<ISO-8601>",
        "generatedBy": "ChiefTechnologyOfficer",
    }


def _validate_block_validator_coverage(
    root: Path,
    run_id: str,
) -> tuple[bool, str]:
    """Verify that every block in ``block-validator-map.json`` has a reachable validator.

    Called during the CODING gate approval path.  Returns ``(is_covered, reason)``.
    """
    run_dir = _run_dir(root, run_id)
    # Locate the block-validator-map from the DESIGNING phase result
    designing_phase = run_dir / "phase-results" / "DESIGNING.json"
    if not designing_phase.exists():
        return False, "DESIGNING phase result not found — cannot verify block-validator-map"

    phase_data = _read_json(designing_phase)
    artifact_refs: list[str] = []
    raw_refs = phase_data.get("artifactRefs", [])
    if isinstance(raw_refs, list):
        artifact_refs = [str(item).strip() for item in raw_refs if str(item).strip()]

    # Walk artifact bindings to locate the block-validator-map file
    bindings_file = run_dir / "artifact-bindings.json"
    block_validator_path: Path | None = None
    if bindings_file.exists():
        bindings = _read_json(bindings_file)
        for binding in bindings.get("bindings", []):
            if str(binding.get("artifactType", "")).strip() != "block-validator-map":
                continue
            refs = binding.get("artifactRefs", [])
            if isinstance(refs, list) and refs:
                candidate = _resolve_artifact(root, str(refs[0]).strip())
                if candidate.exists():
                    block_validator_path = candidate
                    break

    # Fallback: look for the file directly in the artifact refs
    if block_validator_path is None:
        for ref in artifact_refs:
            candidate = _resolve_artifact(root, ref)
            if candidate.exists() and candidate.name in (
                "block-validator-map.json",
                "block-validator-map.yml",
                "block-validator-map.yaml",
            ):
                block_validator_path = candidate
                break

    if block_validator_path is None:
        return (
            False,
            "block-validator-map.json not found in DESIGNING artifacts — "
            "run 'tridev generate-block-validator-map' or re-bind the artifact",
        )

    # Parse the map
    map_data = _read_json(block_validator_path)
    blocks = map_data.get("blockValidators", [])
    if not isinstance(blocks, list) or not blocks:
        return False, "block-validator-map.json contains no blockValidators entries"

    missing: list[str] = []
    waived: list[str] = []
    for block in blocks:
        block_id = str(block.get("blockId", "")).strip()
        validator_type = str(block.get("validatorType", "")).strip().lower()
        validator_path = str(block.get("validatorPath", "")).strip()

        if validator_type == "waived":
            waived.append(block_id)
            continue

        if not validator_path:
            missing.append(f"{block_id} (no validatorPath)")
            continue

        resolved = _resolve_artifact(root, validator_path)
        if not resolved.exists():
            missing.append(f"{block_id} (validator not found: {validator_path})")

    reason_parts: list[str] = []
    if missing:
        reason_parts.append(
            f"{len(missing)} block(s) missing validators: {', '.join(missing)}"
        )
    if waived:
        reason_parts.append(
            f"{len(waived)} block(s) waived: {', '.join(waived)}"
        )
    if not reason_parts:
        reason_parts.append("All blocks have reachable validators")

    if missing:
        return False, " | ".join(reason_parts)
    return True, " | ".join(reason_parts)


def support_runs_root_path(root: str | Path) -> Path:
    return _support_runs_dir(Path(root).resolve())


def support_host_onboard_root_path(root: str | Path) -> Path:
    return _support_root(Path(root).resolve()) / "docs" / "host-onboard"


def _phase_result_file(root: Path, run_id: str, stage: str) -> Path:
    safe_stage = normalize_stage(stage).lower().replace("-", "_")
    return _run_dir(root, run_id) / "phase-results" / f"{safe_stage}.json"


def _ensure_run_exists(root: Path, run_id: str) -> None:
    metadata_file = _run_dir(root, run_id) / "run-metadata.json"
    if not metadata_file.exists():
        raise FileNotFoundError(f"TriDev run does not exist: {run_id}")


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _stable_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _payload_digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_stable_json(payload).encode("utf-8")).hexdigest()


@contextmanager
def _run_write_lock(root: Path, run_id: str):
    lock_file = _run_dir(root, run_id) / ".run.lock"
    try:
        with lock_file.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps({"schemaVersion": SCHEMA_VERSION, "lockedAt": _utc_now()}))
    except FileExistsError as error:
        raise RuntimeError(f"TriDev run is locked: {run_id}") from error
    try:
        yield
    finally:
        lock_file.unlink(missing_ok=True)


def _append_event(root: Path, run_id: str, event: str, payload: dict[str, Any]) -> None:
    event_file = _run_dir(root, run_id) / "events.jsonl"
    record = {
        "schemaVersion": SCHEMA_VERSION,
        "timestamp": _utc_now(),
        "event": event,
        "payload": payload,
    }
    event_file.parent.mkdir(parents=True, exist_ok=True)
    with event_file.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _write_engine_state(root: Path, run_id: str, plan: dict[str, Any], *, last_step_id: str = "") -> None:
    run_dir = _run_dir(root, run_id)
    ledger = _read_engine_step_ledger(root, run_id)
    prior_state_file = run_dir / "workflow-engine-state.json"
    prior_state = _read_json(prior_state_file) if prior_state_file.exists() else {}
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "engineVersion": SCHEMA_VERSION,
        "currentPlanDigest": str(plan.get("planDigest", "")).strip(),
        "currentStage": str(plan.get("currentStage", "")).strip(),
        "nextAction": str(plan.get("nextAction", "")).strip(),
        "executionMode": str(plan.get("executionMode", "")).strip(),
        "stepCount": len(_list_payload_items(ledger, "entries", [])),
        "lastStepId": str(last_step_id).strip() or str(prior_state.get("lastStepId", "")).strip(),
        "updatedAt": _utc_now(),
    }
    _write_json(run_dir / "workflow-engine-state.json", payload)


def _read_engine_step_ledger(root: Path, run_id: str) -> dict[str, Any]:
    ledger_file = _run_dir(root, run_id) / "workflow-engine-step-ledger.json"
    if ledger_file.exists():
        return _read_json(ledger_file)
    return {"schemaVersion": SCHEMA_VERSION, "runId": run_id, "entries": []}


def _engine_step_report_by_id(root: Path, run_id: str, step_id: str) -> dict[str, Any] | None:
    if not str(step_id).strip():
        return None
    ledger = _read_engine_step_ledger(root, run_id)
    for entry in _list_payload_items(ledger, "entries", []):
        if str(entry.get("stepId", "")).strip() == step_id:
            replay = dict(entry)
            replay["replayed"] = True
            return replay
    return None


def _append_engine_step_report(root: Path, run_id: str, report: dict[str, Any]) -> None:
    ledger_file = _run_dir(root, run_id) / "workflow-engine-step-ledger.json"
    payload = _read_engine_step_ledger(root, run_id)
    entries = payload.setdefault("entries", [])
    if not isinstance(entries, list):
        raise ValueError("workflow-engine-step-ledger.json has invalid entries shape")
    step_id = str(report.get("stepId", "")).strip()
    if step_id and any(isinstance(entry, dict) and str(entry.get("stepId", "")).strip() == step_id for entry in entries):
        return
    entries.append(report)
    _write_json(ledger_file, payload)


def _support_files_for_bundle(run_dir: Path, summary_file: Path) -> list[Path]:
    files = [
        run_dir / "run-metadata.json",
        run_dir / "reference-evidence.json",
        run_dir / "gate-ledger.json",
        run_dir / "artifact-bindings.json",
        run_dir / "failure-records.json",
        run_dir / "validation-report.json",
        run_dir / "delivery-manifest.json",
        run_dir / "workflow-engine-plan.json",
        run_dir / "workflow-engine-state.json",
        run_dir / "workflow-engine-step-report.json",
        run_dir / "workflow-engine-step-ledger.json",
        run_dir / "workflow-state.json",
        run_dir / "workflow-history" / "latest.json",
        run_dir / "machine-playbook.json",
        run_dir / "role-work-plan.json",
        run_dir / "role-adapters.json",
        run_dir / "executor-brief.json",
        run_dir / "knowledge-bundle.json",
        run_dir / "host-prompt-context.json",
        run_dir / "coding-task-plan.json",
        run_dir / "coding-task-ledger.json",
        run_dir / "coding-task-step-report.json",
        run_dir / "SESSION_BRIEF.md",
        run_dir / "artifacts" / "release-file-manifest.json",
        summary_file,
        run_dir / "events.jsonl",
    ]
    phase_results_dir = run_dir / "phase-results"
    if phase_results_dir.exists():
        files.extend(sorted(phase_results_dir.glob("*.json")))
    review_state_dir = run_dir / "review-state"
    if review_state_dir.exists():
        files.extend(sorted(review_state_dir.glob("*.json")))
    return files


def _source_artifacts_for_bundle(root: Path, run_id: str) -> list[Path]:
    bindings = _read_json(_run_dir(root, run_id) / "artifact-bindings.json")
    artifacts: list[Path] = []
    seen: set[Path] = set()
    for binding in _list_payload_items(bindings, "bindings", []):
        refs = binding.get("artifactRefs", [])
        if not isinstance(refs, list):
            continue
        for artifact_ref in refs:
            artifact = _resolve_artifact(root, str(artifact_ref))
            if artifact in seen:
                continue
            seen.add(artifact)
            artifacts.append(artifact)
    return artifacts


def _zip_write_if_exists(archive: zipfile.ZipFile, path: Path, arcname: str) -> None:
    if path.exists() and path.is_file():
        archive.write(path, arcname)


def _write_release_integrity(run_dir: Path, run_id: str, release_file: Path) -> Path:
    integrity_file = run_dir / "artifacts" / "release-file-manifest.json"
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "bundle": "release.zip",
        "entries": _zip_entry_manifest(release_file),
        "generatedAt": _utc_now(),
    }
    _write_json(integrity_file, payload)
    return integrity_file


def _zip_entry_manifest(release_file: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    with zipfile.ZipFile(release_file) as archive:
        for info in sorted(archive.infolist(), key=lambda item: item.filename):
            if info.is_dir():
                continue
            entries.append(
                {
                    "path": info.filename,
                    "size": info.file_size,
                    "sha256": hashlib.sha256(archive.read(info.filename)).hexdigest(),
                }
            )
    return entries


def _release_verification_report(run_id: str, issues: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "valid": not issues,
        "issueCount": len(issues),
        "issues": issues,
        "generatedAt": _utc_now(),
    }


def _file_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _artifact_change_evidence(root: Path, paths: list[Path]) -> dict[str, Any]:
    relative_paths = [_relative_to_root(root, path).replace("\\", "/") for path in sorted(paths)]
    if not relative_paths:
        return {"changedFiles": [], "gitDiffDigest": "", "gitDiffStatus": ""}
    file_digests = {
        relative: _file_sha256(path)
        for relative, path in zip(relative_paths, sorted(paths), strict=False)
        if path.exists()
    }
    git_context = _git_change_context(root, relative_paths)
    changed_files = git_context["changedFiles"] or relative_paths
    digest_payload = {
        "artifactRefs": relative_paths,
        "changedFiles": changed_files,
        "gitStatus": git_context["statusEntries"],
        "gitDiff": git_context["diffText"],
        "fileDigests": file_digests,
    }
    return {
        "changedFiles": changed_files,
        "gitDiffDigest": _payload_digest(digest_payload),
        "gitDiffStatus": git_context["status"],
    }


def _git_change_context(root: Path, relative_paths: list[str]) -> dict[str, Any]:
    if not _is_git_worktree(root):
        return {"status": "fallback-file-digest", "changedFiles": [], "statusEntries": [], "diffText": ""}
    status_entries = _git_status_entries(root, relative_paths)
    diff_text = _git_diff_text(root, relative_paths)
    changed_files = [str(item.get("path", "")).strip() for item in status_entries if str(item.get("path", "")).strip()]
    return {
        "status": "captured",
        "changedFiles": _dedupe_items(changed_files),
        "statusEntries": status_entries,
        "diffText": diff_text,
    }


def _is_git_worktree(root: Path) -> bool:
    completed = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return completed.returncode == 0 and completed.stdout.strip().lower() == "true"


def _git_status_entries(root: Path, relative_paths: list[str]) -> list[dict[str, str]]:
    command = ["git", "-C", str(root), "status", "--short", "--untracked-files=all", "--"]
    command.extend(relative_paths)
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if completed.returncode != 0:
        return []
    entries: list[dict[str, str]] = []
    for raw_line in completed.stdout.splitlines():
        line = raw_line.rstrip()
        if not line:
            continue
        status_code = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        if not path:
            continue
        entries.append({"status": status_code, "path": path.replace("\\", "/")})
    return entries


def _git_diff_text(root: Path, relative_paths: list[str]) -> str:
    command = ["git", "-C", str(root), "diff", "--no-ext-diff", "--binary", "--relative", "--"]
    command.extend(relative_paths)
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if completed.returncode != 0:
        return ""
    return completed.stdout[:20000]


def _binding_evidence(root: Path, run_id: str, stage: str, artifact_digest: str) -> dict[str, Any]:
    bindings = _read_json(_run_dir(root, run_id) / "artifact-bindings.json")
    for raw_binding in _list_payload_items(bindings, "bindings", []):
        if str(raw_binding.get("stage", "")).strip() != stage:
            continue
        if str(raw_binding.get("digest", "")).strip() != artifact_digest:
            continue
        return {
            "changedFiles": list(raw_binding.get("changedFiles", [])) if isinstance(raw_binding.get("changedFiles", []), list) else [],
            "gitDiffDigest": str(raw_binding.get("gitDiffDigest", "")).strip(),
            "gitDiffStatus": str(raw_binding.get("gitDiffStatus", "")).strip(),
        }
    return {"changedFiles": [], "gitDiffDigest": "", "gitDiffStatus": ""}


def _stale_binding_reason(root: Path, run_id: str, stage: str, artifact_digest: str) -> str:
    if not artifact_digest:
        return "Approved gate is missing a bound phase artifact digest"
    bindings = _read_json(_run_dir(root, run_id) / "artifact-bindings.json")
    for raw_binding in _list_payload_items(bindings, "bindings", []):
        if str(raw_binding.get("stage", "")).strip() != stage:
            continue
        if str(raw_binding.get("digest", "")).strip() != artifact_digest:
            continue
        artifact_refs = raw_binding.get("artifactRefs", [])
        if not isinstance(artifact_refs, list) or not artifact_refs:
            return f"Bound artifacts for {stage} are missing"
        resolved = [_resolve_artifact(root, str(item)) for item in artifact_refs]
        current_digest = _artifact_digest(root, resolved)
        if current_digest != artifact_digest:
            return f"Bound artifacts changed after the {stage} phase result was recorded"
        return ""
    return f"Missing artifact binding for {stage}"


def _artifact_binding_from_dict(payload: dict[str, Any]) -> ArtifactBinding:
    return ArtifactBinding(
        stage=str(payload.get("stage", "")).strip(),
        artifactRefs=[str(item) for item in payload.get("artifactRefs", []) if str(item).strip()],
        digest=str(payload.get("digest", "")).strip(),
        artifactType=str(payload.get("artifactType", "")).strip() or "generic",
        source=str(payload.get("source", "")).strip(),
        generatedAt=str(payload.get("generatedAt", "")).strip(),
        changedFiles=[str(item) for item in payload.get("changedFiles", []) if str(item).strip()],
        gitDiffDigest=str(payload.get("gitDiffDigest", "")).strip(),
        gitDiffStatus=str(payload.get("gitDiffStatus", "")).strip(),
        schemaVersion=str(payload.get("schemaVersion", "")).strip() or SCHEMA_VERSION,
    )


def _phase_result_from_dict(payload: dict[str, Any]) -> PhaseResult:
    return PhaseResult(
        stage=str(payload.get("stage", "")).strip(),
        status=_normalize_phase_status(str(payload.get("status", "")).strip()),
        branchId=str(payload.get("branchId", "")).strip(),
        artifactRefs=[str(item) for item in payload.get("artifactRefs", []) if str(item).strip()],
        artifactDigest=str(payload.get("artifactDigest", "")).strip(),
        summary=str(payload.get("summary", "")).strip(),
        createdAt=str(payload.get("createdAt", "")).strip(),
        changedFiles=[str(item) for item in payload.get("changedFiles", []) if str(item).strip()],
        gitDiffDigest=str(payload.get("gitDiffDigest", "")).strip(),
        gitDiffStatus=str(payload.get("gitDiffStatus", "")).strip(),
        schemaVersion=str(payload.get("schemaVersion", "")).strip() or SCHEMA_VERSION,
    )


def _gate_entry_from_dict(payload: dict[str, Any]) -> GateLedgerEntry:
    return GateLedgerEntry(
        gateId=str(payload.get("gateId", "")).strip(),
        stage=str(payload.get("stage", "")).strip(),
        status=_normalize_gate_status(str(payload.get("status", "")).strip()),
        approvedBy=str(payload.get("approvedBy", "")).strip(),
        approvedAt=str(payload.get("approvedAt", "")).strip(),
        artifactDigest=str(payload.get("artifactDigest", "")).strip(),
        comments=str(payload.get("comments", "")).strip(),
        changedFiles=[str(item) for item in payload.get("changedFiles", []) if str(item).strip()],
        gitDiffDigest=str(payload.get("gitDiffDigest", "")).strip(),
        gitDiffStatus=str(payload.get("gitDiffStatus", "")).strip(),
        schemaVersion=str(payload.get("schemaVersion", "")).strip() or SCHEMA_VERSION,
    )


def _failure_record_from_dict(payload: dict[str, Any]) -> FailureRecord:
    return FailureRecord(
        failureId=str(payload.get("failureId", "")).strip(),
        stage=str(payload.get("stage", "")).strip(),
        severity=_normalize_failure_severity(str(payload.get("severity", "")).strip()),
        reason=str(payload.get("reason", "")).strip(),
        rollbackTo=str(payload.get("rollbackTo", "")).strip(),
        createdAt=str(payload.get("createdAt", "")).strip(),
        schemaVersion=str(payload.get("schemaVersion", "")).strip() or SCHEMA_VERSION,
    )


def _failure_resolution_from_dict(payload: dict[str, Any]) -> FailureResolution:
    return FailureResolution(
        failureId=str(payload.get("failureId", "")).strip(),
        resolvedBy=str(payload.get("resolvedBy", "")).strip(),
        resolution=str(payload.get("resolution", "")).strip(),
        resumeStage=str(payload.get("resumeStage", "")).strip(),
        resolvedAt=str(payload.get("resolvedAt", "")).strip(),
        schemaVersion=str(payload.get("schemaVersion", "")).strip() or SCHEMA_VERSION,
    )


def _same_phase_result(existing: PhaseResult, candidate: PhaseResult) -> bool:
    return (
        existing.stage == candidate.stage
        and existing.status == candidate.status
        and existing.branchId == candidate.branchId
        and existing.artifactRefs == candidate.artifactRefs
        and existing.artifactDigest == candidate.artifactDigest
        and existing.summary == candidate.summary
        and existing.changedFiles == candidate.changedFiles
        and existing.gitDiffDigest == candidate.gitDiffDigest
        and existing.gitDiffStatus == candidate.gitDiffStatus
    )


def _same_gate_entry(existing: GateLedgerEntry, candidate: GateLedgerEntry) -> bool:
    return (
        existing.gateId == candidate.gateId
        and existing.stage == candidate.stage
        and existing.status == candidate.status
        and existing.approvedBy == candidate.approvedBy
        and existing.artifactDigest == candidate.artifactDigest
        and existing.comments == candidate.comments
        and existing.changedFiles == candidate.changedFiles
        and existing.gitDiffDigest == candidate.gitDiffDigest
        and existing.gitDiffStatus == candidate.gitDiffStatus
    )


def _same_failure_record(existing: FailureRecord, candidate: FailureRecord) -> bool:
    return (
        existing.failureId == candidate.failureId
        and existing.stage == candidate.stage
        and existing.severity == candidate.severity
        and existing.reason == candidate.reason
        and existing.rollbackTo == candidate.rollbackTo
    )


def _same_failure_resolution(existing: FailureResolution, candidate: FailureResolution) -> bool:
    return (
        existing.failureId == candidate.failureId
        and existing.resolvedBy == candidate.resolvedBy
        and existing.resolution == candidate.resolution
        and existing.resumeStage == candidate.resumeStage
    )


def _first_unapproved_stage(approved_stages: set[str]) -> str | None:
    for stage in TRIDEV_STAGE_CHAIN:
        if stage not in approved_stages:
            return stage
    return None


def _latest_failure_record(run_dir: Path) -> FailureRecord | None:
    failure_file = run_dir / "failure-records.json"
    if not failure_file.exists():
        return None
    payload = _read_json(failure_file)
    records = payload.get("records", [])
    if not isinstance(records, list) or not records:
        return None
    latest = records[-1]
    if not isinstance(latest, dict):
        return None
    return _failure_record_from_dict(latest)


def _run_index_entry(root: Path, run_dir: Path) -> dict[str, Any]:
    metadata = _read_json(run_dir / "run-metadata.json")
    run_id = str(metadata.get("runId", "")).strip() or run_dir.name
    manifest_file = run_dir / "delivery-manifest.json"
    release_file = run_dir / "artifacts" / "release.zip"
    latest_failure = _latest_failure_record(run_dir)
    entry = {
        "runId": run_id,
        "task": metadata.get("task", ""),
        "workMode": metadata.get("workMode", "new"),
        "status": metadata.get("status", ""),
        "currentStage": metadata.get("currentStage", ""),
        "updatedAt": metadata.get("updatedAt", ""),
        "blocked": str(metadata.get("status", "")).strip() in {"blocked", "failed"},
        "releaseReady": False,
        "hasReleaseBundle": release_file.exists(),
        "path": _relative_to_root(root, run_dir),
    }
    if latest_failure is not None and entry["blocked"]:
        entry["activeFailure"] = asdict(latest_failure)
    if manifest_file.exists():
        manifest = _read_json(manifest_file)
        entry["releaseReady"] = str(manifest.get("readinessStatus", "")).strip() == "ready"
    return entry


def _resolve_artifact(root: Path, artifact_ref: str) -> Path:
    candidate = Path(artifact_ref)
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    if not resolved.exists() or not resolved.is_file():
        raise ArtifactMissingError(f"Artifact not found: {artifact_ref}")
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Artifact must be inside run root: {artifact_ref}") from error
    return resolved


def _relative_to_root(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _artifact_digest(root: Path, paths: list[Path]) -> str:
    hasher = hashlib.sha256()
    for path in sorted(paths):
        hasher.update(_relative_to_root(root, path).encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(path.read_bytes())
        hasher.update(b"\0")
    return hasher.hexdigest()


def _update_run_state(
    root: Path,
    run_id: str,
    *,
    current_stage: str,
    status: RunStatus,
) -> None:
    metadata_file = _run_dir(root, run_id) / "run-metadata.json"
    payload = _read_json(metadata_file)
    payload["currentStage"] = current_stage
    payload["status"] = status
    payload["updatedAt"] = _utc_now()
    _write_json(metadata_file, payload)


def _status_from_gate(
    entry: GateLedgerEntry,
) -> RunStatus:
    if entry.status == "approved":
        return "running" if entry.stage != "DELIVERY" else "completed"
    if entry.status in {"blocked", "failed"}:
        return entry.status
    return "pending"


def _current_stage_from_gate(entry: GateLedgerEntry) -> str:
    if entry.status != "approved":
        return entry.stage
    current_index = TRIDEV_STAGE_CHAIN.index(entry.stage)
    if current_index + 1 >= len(TRIDEV_STAGE_CHAIN):
        return entry.stage
    return TRIDEV_STAGE_CHAIN[current_index + 1]


def _run_status_from_phase(result: PhaseResult) -> RunStatus:
    if result.status == "completed":
        return "running"
    return cast(RunStatus, result.status)


def _normalize_gate_status(status: str) -> GateStatus:
    normalized = str(status).strip().lower()
    if normalized not in GATE_STATUSES:
        raise ValueError(f"Unknown TriDev gate status: {status}")
    return cast(GateStatus, normalized)


def _normalize_phase_status(status: str) -> PhaseStatus:
    normalized = str(status).strip().lower()
    if normalized not in PHASE_STATUSES:
        raise ValueError(f"Unknown TriDev phase status: {status}")
    return cast(PhaseStatus, normalized)


def _normalize_failure_severity(severity: str) -> FailureSeverity:
    normalized = str(severity).strip().lower()
    if normalized not in FAILURE_SEVERITIES:
        raise ValueError(f"Unknown TriDev failure severity: {severity}")
    return cast(FailureSeverity, normalized)


def _normalize_artifact_type(artifact_type: str, stage: str, root: Path | None = None) -> str:
    canonical_stage = normalize_stage(stage)
    if str(artifact_type).strip():
        normalized = str(artifact_type).strip()
    elif root is None:
        normalized = DEFAULT_STAGE_ARTIFACT_TYPES.get(canonical_stage, "generic")
    else:
        config = load_config(root)
        stage_artifact_types = config.get("stageArtifactTypes", DEFAULT_STAGE_ARTIFACT_TYPES)
        normalized = str(stage_artifact_types.get(canonical_stage, DEFAULT_STAGE_ARTIFACT_TYPES[canonical_stage])).strip()
    if normalized not in ARTIFACT_TYPES:
        raise ValueError(f"Unknown TriDev artifact type: {artifact_type}")
    return normalized


def _phase_result_digest(root: Path, run_id: str, stage: str) -> str:
    phase_file = _phase_result_file(root, run_id, stage)
    if not phase_file.exists():
        return ""
    phase_result = _read_json(phase_file)
    return str(phase_result.get("artifactDigest", "")).strip()


def _enforce_gate_order(root: Path, run_id: str, stage: str) -> None:
    completed = _completed_gate_stages(root, run_id)
    missing = [item for item in _previous_stages(stage) if item not in completed]
    if missing:
        raise WorkflowGateError(
            "Cannot approve a TriDev gate before previous stages are approved",
            stage=stage,
            details={"missingStages": missing, "runId": run_id},
        )
    phase_file = _phase_result_file(root, run_id, stage)
    if not phase_file.exists():
        raise WorkflowGateError(
            "Cannot approve a TriDev gate before its phase result is recorded",
            stage=stage,
            details={"runId": run_id},
        )
    phase_result = _read_json(phase_file)
    if str(phase_result.get("status", "")).strip() != "completed":
        raise WorkflowGateError(
            "Cannot approve a TriDev gate before its phase result is completed",
            stage=stage,
            details={"phaseStatus": str(phase_result.get("status", "")), "runId": run_id},
        )


def _previous_stages(stage: str) -> tuple[str, ...]:
    stage_index = TRIDEV_STAGE_CHAIN.index(normalize_stage(stage))
    return TRIDEV_STAGE_CHAIN[:stage_index]


def _completed_gate_stages(root: Path, run_id: str) -> set[str]:
    ledger = _read_json(_run_dir(root, run_id) / "gate-ledger.json")
    entries = ledger.get("entries", [])
    if not isinstance(entries, list):
        raise ValueError("gate-ledger.json has invalid entries shape")
    return {
        str(entry.get("stage", "")).strip()
        for entry in entries
        if isinstance(entry, dict) and str(entry.get("status", "")).strip() in {"approved", "skipped"}
    }


def _list_payload_items(
    payload: dict[str, Any],
    key: str,
    issues: list[dict[str, str]],
) -> list[dict[str, Any]]:
    items = payload.get(key, [])
    if not isinstance(items, list):
        issues.append({"severity": "error", "code": "invalid-shape", "message": f"{key} must be a list"})
        return []
    typed_items: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if isinstance(item, dict):
            typed_items.append(item)
        else:
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-item",
                    "message": f"{key}[{index}] must be an object",
                }
            )
    return typed_items


def _load_phase_results(root: Path, run_id: str) -> list[dict[str, Any]]:
    phase_results_dir = _run_dir(root, run_id) / "phase-results"
    if not phase_results_dir.exists():
        return []
    return [_read_json(path) for path in sorted(phase_results_dir.glob("*.json"))]


def _workflow_engine_plan(root: Path, run_id: str) -> dict[str, Any]:
    run_dir = _run_dir(root, run_id)
    metadata = _read_json(run_dir / "run-metadata.json")
    resume = resume_run(root, run_id=run_id)
    config = load_config(root)
    current_stage = str(resume.get("currentStage", "")).strip()
    next_action = str(resume.get("nextAction", "")).strip()
    current_contract = _stage_contract(current_stage, config) if current_stage in TRIDEV_STAGE_CHAIN else None
    required_artifact_type = (
        _normalize_artifact_type("", current_stage, root) if current_stage in TRIDEV_STAGE_CHAIN else ""
    )
    execution_mode = _engine_execution_mode(config, next_action)
    plan = {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "engineVersion": SCHEMA_VERSION,
        "task": metadata.get("task", ""),
        "mode": metadata.get("mode", ""),
        "status": metadata.get("status", ""),
        "currentStage": current_stage,
        "nextAction": next_action,
        "executionMode": execution_mode,
        "canAutoExecute": execution_mode == "auto",
        "businessOwner": current_contract.businessOwner if current_contract is not None else "",
        "actingOwner": current_contract.actingOwner if current_contract is not None else "",
        "nextOwner": current_contract.executionOwner if current_contract is not None else "",
        "moduleExecutor": current_contract.moduleExecutor if current_contract is not None else "",
        "gateOwner": current_contract.gateOwner if current_contract is not None else "",
        "participantRoles": list(current_contract.participantRoles) if current_contract is not None else [],
        "stageObjective": current_contract.objective if current_contract is not None else "",
        "superDevReferenceStages": list(current_contract.superDevReferenceStages) if current_contract is not None else [],
        "requiredArtifactType": required_artifact_type,
        "requiredInputs": _required_inputs_for_action(
            next_action,
            current_stage,
            required_artifact_type,
            current_contract,
        ),
        "stagePlan": _stage_plan(root, run_id, config),
    }
    if "activeFailure" in resume:
        plan["activeFailure"] = resume["activeFailure"]
    plan["planDigest"] = _payload_digest(plan)
    plan["generatedAt"] = _utc_now()
    return plan


def _stage_plan(root: Path, run_id: str, config: dict[str, Any]) -> list[dict[str, Any]]:
    ledger = _read_json(_run_dir(root, run_id) / "gate-ledger.json")
    entries = _list_payload_items(ledger, "entries", [])
    plan: list[dict[str, Any]] = []
    for stage in TRIDEV_STAGE_CHAIN:
        contract = _stage_contract(stage, config)
        phase = _phase_payload(root, run_id, stage)
        gate = _gate_payload(entries, stage)
        phase_status = str(phase.get("status", "pending")).strip() if phase else "pending"
        gate_status = str(gate.get("status", "pending")).strip() if gate else "pending"
        plan.append(
            {
                "stage": stage,
                "title": contract.title,
                "businessOwner": contract.businessOwner,
                "actingOwner": contract.actingOwner,
                "owner": contract.executionOwner,
                "moduleExecutor": contract.moduleExecutor,
                "gateOwner": contract.gateOwner,
                "participantRoles": list(contract.participantRoles),
                "objective": contract.objective,
                "requiredArtifactType": contract.producedArtifactType,
                "requiredInputArtifacts": list(contract.requiredInputArtifacts),
                "superDevReferenceStages": list(contract.superDevReferenceStages),
                "phaseStatus": phase_status,
                "gateStatus": gate_status,
                "phaseRecorded": phase is not None,
                "gateRecorded": gate is not None,
                "readyForGate": phase_status == "completed" and gate_status == "pending",
                "completed": gate_status in {"approved", "skipped"},
            }
        )
    return plan


def _phase_payload(root: Path, run_id: str, stage: str) -> dict[str, Any] | None:
    phase_file = _phase_result_file(root, run_id, stage)
    if not phase_file.exists():
        return None
    return _read_json(phase_file)


def _gate_payload(entries: list[dict[str, Any]], stage: str) -> dict[str, Any] | None:
    for entry in reversed(entries):
        if str(entry.get("stage", "")).strip() == stage:
            return entry
    return None


def _stage_contract(stage: str, config: dict[str, Any] | None = None) -> StageContract:
    canonical_stage = normalize_stage(stage)
    titles = {
        "DISCOVERY": "Discovery / 任务澄清",
        "INTELLIGENCE": "Intelligence / 结构化输入",
        "DESIGNING": "Designing / 技术设计",
        "CODING": "Coding / 开发实现",
        "VERIFY-INTEGRATION": "Verify-Integration / 集成验证",
        "REDTEAM": "Redteam / 对抗审查",
        "QA": "QA / 质量门禁",
        "DEPLOYMENT": "Deployment / 部署交付",
        "ASSURANCE": "Assurance / 运行保障",
        "DELIVERY": "Delivery / 最终交付",
    }
    return StageContract(
        stage=canonical_stage,
        title=titles[canonical_stage],
        businessOwner=DEFAULT_STAGE_BUSINESS_OWNERS[canonical_stage],
        actingOwner=DEFAULT_STAGE_ACTING_OWNERS[canonical_stage],
        executionOwner=DEFAULT_STAGE_EXECUTION_OWNERS[canonical_stage],
        moduleExecutor=DEFAULT_STAGE_MODULE_EXECUTORS[canonical_stage],
        gateOwner=_stage_gate_owner(config or {}, canonical_stage),
        participantRoles=DEFAULT_STAGE_PARTICIPANTS[canonical_stage],
        requiredInputArtifacts=DEFAULT_STAGE_REQUIRED_INPUT_ARTIFACTS[canonical_stage],
        producedArtifactType=DEFAULT_STAGE_ARTIFACT_TYPES[canonical_stage],
        objective=DEFAULT_STAGE_OBJECTIVES[canonical_stage],
        superDevReferenceStages=DEFAULT_STAGE_SUPER_DEV_REFERENCES[canonical_stage],
    )


def _stage_owner(config: dict[str, Any], stage: str) -> str:
    if stage not in TRIDEV_STAGE_CHAIN:
        return ""
    return _stage_contract(stage, config).executionOwner


def _stage_gate_owner(config: dict[str, Any], stage: str) -> str:
    if stage not in TRIDEV_STAGE_CHAIN:
        return ""
    owners = config.get("gateOwnerDefaults", DEFAULT_STAGE_GATE_OWNERS)
    if not isinstance(owners, dict):
        return DEFAULT_STAGE_GATE_OWNERS[stage]
    return str(owners.get(stage, DEFAULT_STAGE_GATE_OWNERS[stage])).strip()


def _engine_execution_mode(config: dict[str, Any], action: str) -> str:
    policy = config.get("enginePolicy", DEFAULT_ENGINE_POLICY)
    if not isinstance(policy, dict):
        policy = DEFAULT_ENGINE_POLICY
    if action in _policy_actions(policy, "autoExecutableActions"):
        return "auto"
    if action in _policy_actions(policy, "manualApprovalActions"):
        return "manual-approval"
    if action in _policy_actions(policy, "manualReleaseActions"):
        return "manual-release"
    return "blocked"


def _policy_actions(policy: dict[str, Any], key: str) -> set[str]:
    raw_actions = policy.get(key, DEFAULT_ENGINE_POLICY.get(key, []))
    if not isinstance(raw_actions, list):
        return set(DEFAULT_ENGINE_POLICY.get(key, []))
    return {str(item).strip() for item in raw_actions if str(item).strip()}


def _required_inputs_for_action(
    action: str,
    stage: str,
    artifact_type: str,
    contract: StageContract | None = None,
) -> list[str]:
    if action == "record-phase-result":
        upstream = [
            f"upstreamArtifact:{item}"
            for item in (contract.requiredInputArtifacts if contract is not None else ())
        ]
        return _dedupe_items([*upstream, f"artifact:{artifact_type}", "summary"])
    if action == "approve-gate":
        return ["approvedBy"]
    if action == "resolve-failure":
        return ["resolvedBy", "resolution"]
    if action == "create-release-bundle":
        return ["allowRelease"]
    return [stage] if stage else []


def _dedupe_items(items: list[str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for item in items:
        normalized = str(item).strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        ordered.append(normalized)
    return ordered


def _enforce_phase_result_order(metadata: dict[str, Any], stage: str, run_id: str) -> None:
    current_stage = str(metadata.get("currentStage", "")).strip()
    if stage == current_stage:
        return
    raise WorkflowGateError(
        "Phase result must be recorded for the current workflow stage",
        stage=stage,
        details={"runId": run_id, "currentStage": current_stage},
    )


def _validate_metadata(metadata: dict[str, Any], issues: list[dict[str, str]]) -> None:
    _validate_schema_version(metadata, "run-metadata", issues)
    stage = str(metadata.get("currentStage", "")).strip()
    status = str(metadata.get("status", "")).strip()
    if stage not in TRIDEV_STAGE_CHAIN:
        issues.append({"severity": "error", "code": "invalid-stage", "message": stage})
    if status not in RUN_STATUSES:
        issues.append({"severity": "error", "code": "invalid-run-status", "message": status})
    for required_key in ("runId", "mode", "task", "createdAt", "updatedAt"):
        if not str(metadata.get(required_key, "")).strip():
            issues.append(
                {
                    "severity": "error",
                    "code": "missing-metadata",
                    "message": required_key,
                }
            )


def _validate_reference_evidence(run_dir: Path, issues: list[dict[str, str]]) -> None:
    evidence_file = run_dir / "reference-evidence.json"
    if not evidence_file.exists():
        issues.append(
            {
                "severity": "error",
                "code": "missing-reference-evidence",
                "message": "reference-evidence.json is required for production TriDev runs",
            }
        )
        return
    evidence = _read_json(evidence_file)
    _validate_schema_version(evidence, "reference-evidence", issues)
    for required_key in ("upstream", "referencePath", "vendorPath", "license", "commit"):
        if not str(evidence.get(required_key, "")).strip():
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-reference-evidence",
                    "message": required_key,
                }
            )


def _validate_artifact_bindings(
    root: Path,
    bindings: dict[str, Any],
    issues: list[dict[str, str]],
) -> dict[str, str]:
    _validate_schema_version(bindings, "artifact-bindings", issues)
    binding_digests: dict[str, str] = {}
    for index, binding in enumerate(_list_payload_items(bindings, "bindings", issues)):
        _validate_schema_version(binding, f"bindings[{index}]", issues)
        stage = str(binding.get("stage", "")).strip()
        try:
            canonical_stage = normalize_stage(stage)
        except ValueError:
            issues.append({"severity": "error", "code": "invalid-binding-stage", "message": stage})
            continue
        artifact_type = str(binding.get("artifactType", "")).strip()
        if artifact_type not in ARTIFACT_TYPES:
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-artifact-type",
                    "message": f"{canonical_stage}: {artifact_type}",
                }
            )
        artifact_refs = binding.get("artifactRefs", [])
        if not isinstance(artifact_refs, list) or not artifact_refs:
            issues.append(
                {
                    "severity": "error",
                    "code": "missing-binding-artifacts",
                    "message": f"bindings[{index}]",
                }
            )
            continue
        resolved: list[Path] = []
        for item in artifact_refs:
            try:
                resolved.append(_resolve_artifact(root, str(item)))
            except (ArtifactMissingError, ValueError) as error:
                issues.append(
                    {
                        "severity": "error",
                        "code": "artifact-missing",
                        "message": f"{stage}: {error}",
                    }
                )
        if len(resolved) != len(artifact_refs):
            continue
        expected_digest = _artifact_digest(root, resolved)
        actual_digest = str(binding.get("digest", "")).strip()
        if actual_digest != expected_digest:
            issues.append(
                {
                    "severity": "error",
                    "code": "artifact-digest-mismatch",
                    "message": f"{stage}: {actual_digest}",
                }
            )
        binding_digests[actual_digest] = stage
    return binding_digests


def _validate_gate_entry(
    entry: dict[str, Any],
    binding_digests: dict[str, str],
    approved_stages: list[str],
    issues: list[dict[str, str]],
) -> None:
    _validate_schema_version(entry, "gate-entry", issues)
    stage = str(entry.get("stage", "")).strip()
    status = str(entry.get("status", "")).strip()
    try:
        canonical_stage = normalize_stage(stage)
    except ValueError:
        issues.append({"severity": "error", "code": "invalid-gate-stage", "message": stage})
        return
    if status not in GATE_STATUSES:
        issues.append({"severity": "error", "code": "invalid-gate-status", "message": status})
        return
    if status == "approved":
        approved_stages.append(canonical_stage)
        if not str(entry.get("approvedBy", "")).strip() or not str(entry.get("approvedAt", "")).strip():
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-gate-approval",
                    "message": canonical_stage,
                }
            )
        digest = str(entry.get("artifactDigest", "")).strip()
        if not digest or digest not in binding_digests:
            issues.append(
                {
                    "severity": "error",
                    "code": "missing-gate-artifact-digest",
                    "message": canonical_stage,
                }
            )


def _validate_approved_stage_order(
    approved_stages: list[str],
    issues: list[dict[str, str]],
) -> None:
    approved = set(approved_stages)
    for stage in approved_stages:
        missing = [item for item in _previous_stages(stage) if item not in approved]
        if missing:
            issues.append(
                {
                    "severity": "error",
                    "code": "stage-order-violation",
                    "message": f"{stage} missing previous stages: {', '.join(missing)}",
                }
            )


def _validate_phase_results(
    root: Path,
    run_id: str,
    binding_digests: dict[str, str],
    issues: list[dict[str, str]],
) -> None:
    phase_results_dir = _run_dir(root, run_id) / "phase-results"
    if not phase_results_dir.exists():
        issues.append(
            {
                "severity": "error",
                "code": "missing-phase-results",
                "message": "phase-results directory is required",
            }
        )
        return
    for phase_file in sorted(phase_results_dir.glob("*.json")):
        result = _read_json(phase_file)
        _validate_schema_version(result, str(phase_file.name), issues)
        stage = str(result.get("stage", "")).strip()
        status = str(result.get("status", "")).strip()
        try:
            normalize_stage(stage)
        except ValueError:
            issues.append({"severity": "error", "code": "invalid-phase-stage", "message": stage})
        if status not in PHASE_STATUSES:
            issues.append({"severity": "error", "code": "invalid-phase-status", "message": status})
        digest = str(result.get("artifactDigest", "")).strip()
        if status == "completed" and (not digest or digest not in binding_digests):
            issues.append(
                {
                    "severity": "error",
                    "code": "missing-phase-artifact-digest",
                    "message": stage,
                }
            )


def _validate_failure_records(payload: dict[str, Any], issues: list[dict[str, str]]) -> None:
    _validate_schema_version(payload, "failure-records", issues)
    for index, record in enumerate(_list_payload_items(payload, "records", issues)):
        _validate_schema_version(record, f"failure-records[{index}]", issues)
        stage = str(record.get("stage", "")).strip()
        rollback_to = str(record.get("rollbackTo", "")).strip()
        severity = str(record.get("severity", "")).strip()
        try:
            canonical_stage = normalize_stage(stage)
            canonical_rollback = normalize_stage(rollback_to)
        except ValueError:
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-failure-stage",
                    "message": f"{stage} -> {rollback_to}",
                }
            )
            continue
        if severity not in FAILURE_SEVERITIES:
            issues.append({"severity": "error", "code": "invalid-failure-severity", "message": severity})
        if TRIDEV_STAGE_CHAIN.index(canonical_rollback) > TRIDEV_STAGE_CHAIN.index(canonical_stage):
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-failure-rollback",
                    "message": f"{canonical_stage} -> {canonical_rollback}",
                }
            )
        for required_key in ("failureId", "reason", "createdAt"):
            if not str(record.get(required_key, "")).strip():
                issues.append(
                    {
                        "severity": "error",
                        "code": "invalid-failure-record",
                        "message": required_key,
                    }
                )


def _validate_schema_version(
    payload: dict[str, Any],
    label: str,
    issues: list[dict[str, str]],
) -> None:
    if str(payload.get("schemaVersion", "")).strip() != SCHEMA_VERSION:
        issues.append(
            {
                "severity": "error",
                "code": "invalid-schema-version",
                "message": label,
            }
        )


def _validate_config(payload: dict[str, Any], issues: list[dict[str, str]]) -> None:
    _validate_schema_version(payload, TRIDEV_CONFIG_FILE, issues)
    support_root = payload.get("supportRoot", "")
    if support_root is not None and not isinstance(support_root, str):
        issues.append({"severity": "error", "code": "invalid-config-shape", "message": "supportRoot"})
    allowed_artifact_types = payload.get("allowedArtifactTypes", list(ARTIFACT_TYPES))
    if not isinstance(allowed_artifact_types, list):
        issues.append({"severity": "error", "code": "invalid-config-shape", "message": "allowedArtifactTypes"})
    else:
        for raw_artifact_type in allowed_artifact_types:
            artifact_type = str(raw_artifact_type).strip()
            if artifact_type not in ARTIFACT_TYPES:
                issues.append(
                    {
                        "severity": "error",
                        "code": "invalid-config-artifact-type",
                        "message": artifact_type,
                    }
                )
    stage_artifact_types = payload.get("stageArtifactTypes", {})
    if not isinstance(stage_artifact_types, dict):
        issues.append({"severity": "error", "code": "invalid-config-shape", "message": "stageArtifactTypes"})
        return
    for raw_stage, raw_artifact_type in stage_artifact_types.items():
        try:
            stage = normalize_stage(str(raw_stage))
        except ValueError:
            issues.append({"severity": "error", "code": "invalid-config-stage", "message": str(raw_stage)})
            continue
        artifact_type = str(raw_artifact_type).strip()
        if artifact_type not in ARTIFACT_TYPES:
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-config-artifact-type",
                    "message": f"{stage}: {artifact_type}",
                }
            )
    gate_owner_defaults = payload.get("gateOwnerDefaults", DEFAULT_STAGE_GATE_OWNERS)
    if not isinstance(gate_owner_defaults, dict):
        issues.append({"severity": "error", "code": "invalid-config-shape", "message": "gateOwnerDefaults"})
        return
    for raw_stage, raw_owner in gate_owner_defaults.items():
        try:
            stage = normalize_stage(str(raw_stage))
        except ValueError:
            issues.append({"severity": "error", "code": "invalid-config-stage", "message": str(raw_stage)})
            continue
        if not str(raw_owner).strip():
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid-config-owner",
                    "message": stage,
                }
            )
    engine_policy = payload.get("enginePolicy", DEFAULT_ENGINE_POLICY)
    if not isinstance(engine_policy, dict):
        issues.append({"severity": "error", "code": "invalid-config-shape", "message": "enginePolicy"})
        return
    allowed_actions = {"record-phase-result", "approve-gate", "resolve-failure", "create-release-bundle"}
    for policy_key in ("autoExecutableActions", "manualApprovalActions", "manualReleaseActions"):
        raw_actions = engine_policy.get(policy_key, DEFAULT_ENGINE_POLICY[policy_key])
        if not isinstance(raw_actions, list):
            issues.append({"severity": "error", "code": "invalid-config-shape", "message": f"enginePolicy.{policy_key}"})
            continue
        for raw_action in raw_actions:
            action = str(raw_action).strip()
            if action not in allowed_actions:
                issues.append(
                    {
                        "severity": "error",
                        "code": "invalid-config-engine-action",
                        "message": f"{policy_key}: {action}",
                    }
                )
