from __future__ import annotations

import hashlib
import json
import zipfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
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
    "market-report",
    "prd",
    "ops-plan",
    "budget-guard",
    "tech-plan",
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
DEFAULT_STAGE_GATE_OWNERS: dict[str, str] = {
    "DISCOVERY": "CEOChiefOfStaff",
    "INTELLIGENCE": "CPO",
    "DESIGNING": "CTO",
    "CODING": "CTO",
    "VERIFY-INTEGRATION": "TriTest",
    "REDTEAM": "TriTest",
    "QA": "TriTest",
    "DEPLOYMENT": "TriDeployment",
    "ASSURANCE": "TriTest",
    "DELIVERY": "CEOChiefOfStaff",
}
DEFAULT_STAGE_EXECUTION_OWNERS: dict[str, str] = {
    "DISCOVERY": "CEOChiefOfStaff",
    "INTELLIGENCE": "CMO",
    "DESIGNING": "CTO",
    "CODING": "TriDev",
    "VERIFY-INTEGRATION": "TriTest",
    "REDTEAM": "TriTest",
    "QA": "TriTest",
    "DEPLOYMENT": "TriDeployment",
    "ASSURANCE": "COO",
    "DELIVERY": "CEOChiefOfStaff",
}
DEFAULT_STAGE_PARTICIPANTS: dict[str, tuple[str, ...]] = {
    "DISCOVERY": ("CEO", "CEOChiefOfStaff", "CMO"),
    "INTELLIGENCE": ("CMO", "COO", "CFO", "CPO"),
    "DESIGNING": ("CPO", "CTO"),
    "CODING": ("CTO", "TriDev"),
    "VERIFY-INTEGRATION": ("TriDev", "TriTest"),
    "REDTEAM": ("TriDev", "TriTest", "CTO"),
    "QA": ("TriDev", "TriTest", "CPO"),
    "DEPLOYMENT": ("TriDeployment", "TriDev", "COO"),
    "ASSURANCE": ("COO", "CFO", "TriDeployment", "TriTest"),
    "DELIVERY": ("CEO", "CEOChiefOfStaff", "COO", "CFO"),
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
    executionOwner: str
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


def create_run(
    root: str | Path,
    *,
    task: str,
    mode: str = "copilot-local",
    branch_id: str = "main",
    run_id: str | None = None,
    reference_evidence: ReferenceEvidence | None = None,
) -> TriDevRunState:
    if not str(task).strip():
        raise ValueError("task is required")
    root_path = Path(root).resolve()
    timestamp = _utc_now()
    state = TriDevRunState(
        runId=run_id or _default_run_id(timestamp),
        mode=str(mode).strip() or "copilot-local",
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
    return state


def write_default_config(root: str | Path, *, overwrite: bool = False) -> Path:
    root_path = Path(root).resolve()
    config_file = root_path / TRIDEV_CONFIG_FILE
    if config_file.exists() and not overwrite:
        raise FileExistsError(f"TriDev config already exists: {config_file}")
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "defaultMode": "copilot-local",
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

        metadata = _read_json(_run_dir(root_path, run_id) / "run-metadata.json")
        result = PhaseResult(
            stage=canonical_stage,
            status=normalized_status,
            branchId=str(branch_id).strip() or str(metadata.get("branchId", "")).strip() or "main",
            artifactRefs=normalized_refs,
            artifactDigest=artifact_digest,
            summary=str(summary).strip(),
            createdAt=_utc_now(),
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
    binding = ArtifactBinding(
        stage=canonical_stage,
        artifactRefs=[_relative_to_root(root_path, item) for item in resolved],
        digest=digest,
        artifactType=normalized_artifact_type,
        source=str(source).strip() or "manual",
        generatedAt=_utc_now(),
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
        else:
            artifact_digest = _phase_result_digest(root_path, run_id, canonical_stage)
        if normalized_status == "approved" and not artifact_digest:
            raise WorkflowGateError(
                "Approved gates require a bound artifact digest",
                stage=canonical_stage,
                details={"runId": run_id},
            )

        entry = GateLedgerEntry(
            gateId=gate_id or f"{canonical_stage.lower().replace('-', '_')}-gate",
            stage=canonical_stage,
            status=normalized_status,
            approvedBy=str(approved_by).strip(),
            approvedAt=_utc_now() if normalized_status == "approved" else "",
            artifactDigest=artifact_digest,
            comments=str(comments).strip(),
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
    return report


def generate_run_index(root: str | Path) -> Path:
    root_path = Path(root).resolve()
    runs_dir = root_path / "docs" / "runs"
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
    return root / "docs" / "runs" / str(run_id).strip()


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
        run_dir / "artifacts" / "release-file-manifest.json",
        summary_file,
        run_dir / "events.jsonl",
    ]
    phase_results_dir = run_dir / "phase-results"
    if phase_results_dir.exists():
        files.extend(sorted(phase_results_dir.glob("*.json")))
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


def _artifact_binding_from_dict(payload: dict[str, Any]) -> ArtifactBinding:
    return ArtifactBinding(
        stage=str(payload.get("stage", "")).strip(),
        artifactRefs=[str(item) for item in payload.get("artifactRefs", []) if str(item).strip()],
        digest=str(payload.get("digest", "")).strip(),
        artifactType=str(payload.get("artifactType", "")).strip() or "generic",
        source=str(payload.get("source", "")).strip(),
        generatedAt=str(payload.get("generatedAt", "")).strip(),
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
    )


def _same_gate_entry(existing: GateLedgerEntry, candidate: GateLedgerEntry) -> bool:
    return (
        existing.gateId == candidate.gateId
        and existing.stage == candidate.stage
        and existing.status == candidate.status
        and existing.approvedBy == candidate.approvedBy
        and existing.artifactDigest == candidate.artifactDigest
        and existing.comments == candidate.comments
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
        "nextOwner": current_contract.executionOwner if current_contract is not None else "",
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
                "owner": contract.executionOwner,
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
        executionOwner=DEFAULT_STAGE_EXECUTION_OWNERS[canonical_stage],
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
