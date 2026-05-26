from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tridev.workflow import (
    ReferenceEvidence,
    SCHEMA_VERSION,
    WorkflowGateError,
    create_run,
    create_release_bundle,
    generate_run_index,
    generate_delivery_manifest,
    generate_workflow_engine_plan,
    normalize_stage,
    record_failure,
    record_gate,
    record_phase_result,
    resolve_failure,
    resume_run,
    run_workflow_engine_step,
    summarize_run,
    validate_run,
    verify_release_bundle,
    write_default_config,
)
from tridev.workflow import TRIDEV_STAGE_CHAIN


def _reference_evidence() -> ReferenceEvidence:
    return ReferenceEvidence(
        upstream="https://github.com/shangyankeji/super-dev",
        referencePath="TriMetaverse/reference/super-dev",
        vendorPath="TriDev/vendor/super-dev",
        license="MIT",
        commit="d06e640153bd83fc63ef716e1149cf2b2bbf02ed",
        capabilityMapping=["gate"],
        exclusions=["host onboarding"],
    )


def _write_artifact(root: Path, name: str) -> str:
    artifact = root / "docs" / name
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(f"# {name}\n", encoding="utf-8")
    return f"docs/{name}"


def _stage_gate_approver(stage: str) -> str:
    return {
        "discovery": "CEOChiefOfStaff",
        "intelligence": "CPO",
        "designing": "CTO",
        "coding": "CTO",
        "verify-integration": "TriTest",
        "redteam": "TriTest",
        "qa": "TriTest",
        "deployment": "TriDeployment",
        "assurance": "TriTest",
        "delivery": "CEOChiefOfStaff",
    }[stage]


def _complete_stage(root: Path, run_id: str, stage: str, artifact_name: str) -> str:
    artifact_ref = _write_artifact(root, artifact_name)
    record_phase_result(
        root,
        run_id=run_id,
        stage=stage,
        status="completed",
        artifact_refs=[artifact_ref],
        summary=f"{stage} done",
    )
    record_gate(
        root,
        run_id=run_id,
        stage=stage,
        status="approved",
        approved_by=_stage_gate_approver(stage),
    )
    return artifact_ref


class TriDevWorkflowTests(unittest.TestCase):
    def test_normalize_super_dev_and_tridev_stage_names(self) -> None:
        self.assertEqual(normalize_stage("baseline"), "DISCOVERY")
        self.assertEqual(normalize_stage("docs_confirm"), "INTELLIGENCE")
        self.assertEqual(normalize_stage("spec"), "DESIGNING")
        self.assertEqual(normalize_stage("quality"), "QA")
        self.assertEqual(normalize_stage("VERIFY_INTEGRATION"), "VERIFY-INTEGRATION")

    def test_create_run_writes_metadata_and_reference_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            evidence = _reference_evidence()

            state = create_run(root, run_id="demo-run", task="build first slice", reference_evidence=evidence)

            self.assertEqual(state.currentStage, "DISCOVERY")
            metadata = json.loads((root / "docs" / "runs" / "demo-run" / "run-metadata.json").read_text())
            reference = json.loads(
                (root / "docs" / "runs" / "demo-run" / "reference-evidence.json").read_text()
            )
            self.assertEqual(metadata["status"], "pending")
            self.assertEqual(metadata["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(reference["license"], "MIT")
            self.assertEqual(reference["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(reference["capabilityMapping"], ["gate"])
            events = (root / "docs" / "runs" / "demo-run" / "events.jsonl").read_text(
                encoding="utf-8"
            )
            self.assertIn("run_created", events)

    def test_record_phase_result_and_gate_update_run_state_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="gate-run", task="prove gate", reference_evidence=_reference_evidence())

            phase = record_phase_result(
                root,
                run_id="gate-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )

            entry = record_gate(
                root,
                run_id="gate-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            run_dir = root / "docs" / "runs" / "gate-run"
            metadata = json.loads((run_dir / "run-metadata.json").read_text())
            ledger = json.loads((run_dir / "gate-ledger.json").read_text())
            bindings = json.loads((run_dir / "artifact-bindings.json").read_text())
            self.assertEqual(phase.stage, "DISCOVERY")
            self.assertEqual(entry.stage, "DISCOVERY")
            self.assertEqual(metadata["currentStage"], "INTELLIGENCE")
            self.assertEqual(metadata["status"], "running")
            self.assertEqual(ledger["entries"][0]["artifactDigest"], bindings["bindings"][0]["digest"])
            self.assertEqual(ledger["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(bindings["schemaVersion"], SCHEMA_VERSION)

    def test_phase_and_gate_writes_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="idempotent-run", task="prove idempotency", reference_evidence=_reference_evidence())

            first_phase = record_phase_result(
                root,
                run_id="idempotent-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            second_phase = record_phase_result(
                root,
                run_id="idempotent-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            first_gate = record_gate(
                root,
                run_id="idempotent-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )
            second_gate = record_gate(
                root,
                run_id="idempotent-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            run_dir = root / "docs" / "runs" / "idempotent-run"
            ledger = json.loads((run_dir / "gate-ledger.json").read_text())
            bindings = json.loads((run_dir / "artifact-bindings.json").read_text())
            self.assertEqual(first_phase.artifactDigest, second_phase.artifactDigest)
            self.assertEqual(first_gate.artifactDigest, second_gate.artifactDigest)
            self.assertEqual(len(ledger["entries"]), 1)
            self.assertEqual(len(bindings["bindings"]), 1)

    def test_artifact_bindings_include_typed_stage_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "prd.md")
            create_run(root, run_id="typed-run", task="typed artifacts", reference_evidence=_reference_evidence())
            _complete_stage(root, "typed-run", "discovery", "discovery.md")

            phase = record_phase_result(
                root,
                run_id="typed-run",
                stage="intelligence",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="prd done",
            )

            bindings = json.loads((root / "docs" / "runs" / "typed-run" / "artifact-bindings.json").read_text())
            intelligence_binding = next(
                item for item in bindings["bindings"] if item["stage"] == "INTELLIGENCE"
            )
            self.assertEqual(intelligence_binding["artifactType"], "prd")
            self.assertEqual(phase.stage, "INTELLIGENCE")
            self.assertTrue(validate_run(root, run_id="typed-run")["valid"])

    def test_config_can_override_default_stage_artifact_type(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "design.md")
            write_default_config(root)
            config_file = root / "tridev.config.json"
            config = json.loads(config_file.read_text(encoding="utf-8"))
            config["stageArtifactTypes"]["DESIGNING"] = "prd"
            config_file.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
            create_run(root, run_id="configured-run", task="configured", reference_evidence=_reference_evidence())
            _complete_stage(root, "configured-run", "discovery", "configured-discovery.md")
            _complete_stage(root, "configured-run", "intelligence", "configured-intelligence.md")

            record_phase_result(
                root,
                run_id="configured-run",
                stage="designing",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="design done",
            )

            bindings = json.loads(
                (root / "docs" / "runs" / "configured-run" / "artifact-bindings.json").read_text(encoding="utf-8")
            )
            designing_binding = next(
                item for item in bindings["bindings"] if item["stage"] == "DESIGNING"
            )
            self.assertEqual(designing_binding["artifactType"], "prd")

    def test_unknown_artifact_type_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "unknown.md")
            create_run(root, run_id="bad-type-run", task="bad type", reference_evidence=_reference_evidence())

            with self.assertRaises(ValueError):
                record_phase_result(
                    root,
                    run_id="bad-type-run",
                    stage="discovery",
                    status="completed",
                    artifact_refs=[artifact_ref],
                    artifact_type="unknown-type",
                    summary="bad",
                )

    def test_phase_result_must_follow_current_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "intelligence.md")
            create_run(root, run_id="phase-order-run", task="phase order", reference_evidence=_reference_evidence())

            with self.assertRaises(WorkflowGateError):
                record_phase_result(
                    root,
                    run_id="phase-order-run",
                    stage="intelligence",
                    status="completed",
                    artifact_refs=[artifact_ref],
                    summary="cannot skip discovery",
                )

    def test_resume_run_points_to_gate_or_next_phase(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="resume-run", task="resume", reference_evidence=_reference_evidence())

            initial = resume_run(root, run_id="resume-run")
            self.assertEqual(initial["currentStage"], "DISCOVERY")
            self.assertEqual(initial["nextAction"], "record-phase-result")

            record_phase_result(
                root,
                run_id="resume-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            waiting_gate = resume_run(root, run_id="resume-run")
            self.assertEqual(waiting_gate["nextAction"], "approve-gate")

            record_gate(
                root,
                run_id="resume-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )
            next_phase = resume_run(root, run_id="resume-run")
            self.assertEqual(next_phase["currentStage"], "INTELLIGENCE")
            self.assertEqual(next_phase["nextAction"], "record-phase-result")

    def test_workflow_engine_plan_assigns_next_owner_and_required_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="engine-plan-run", task="engine plan", reference_evidence=_reference_evidence())

            plan_file = generate_workflow_engine_plan(root, run_id="engine-plan-run")
            plan = json.loads(plan_file.read_text(encoding="utf-8"))

            self.assertEqual(plan["currentStage"], "DISCOVERY")
            self.assertEqual(plan["nextAction"], "record-phase-result")
            self.assertEqual(plan["nextOwner"], "CEOChiefOfStaff")
            self.assertEqual(plan["gateOwner"], "CEOChiefOfStaff")
            self.assertEqual(plan["requiredArtifactType"], "reference-evidence")
            self.assertEqual(plan["executionMode"], "auto")
            self.assertTrue(plan["canAutoExecute"])
            self.assertTrue(plan["planDigest"])
            self.assertIn("CEO", plan["participantRoles"])
            self.assertIn("CMO", plan["participantRoles"])
            self.assertIn("research", plan["superDevReferenceStages"])
            self.assertIn("upstreamArtifact:reference-evidence", plan["requiredInputs"])
            self.assertIn("artifact:reference-evidence", plan["requiredInputs"])
            self.assertEqual(plan["stagePlan"][0]["stage"], "DISCOVERY")
            self.assertEqual(plan["stagePlan"][0]["gateOwner"], "CEOChiefOfStaff")
            self.assertEqual(plan["stagePlan"][1]["owner"], "CMO")
            self.assertEqual(plan["stagePlan"][1]["gateOwner"], "CPO")
            self.assertIn("market-report", plan["stagePlan"][1]["requiredInputArtifacts"])
            self.assertIn("docs", plan["stagePlan"][1]["superDevReferenceStages"])

    def test_workflow_engine_plan_separates_execution_owner_from_gate_owner(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="engine-owner-run", task="owner split", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="engine-owner-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_gate(
                root,
                run_id="engine-owner-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            plan = json.loads(generate_workflow_engine_plan(root, run_id="engine-owner-run").read_text(encoding="utf-8"))

            self.assertEqual(plan["currentStage"], "INTELLIGENCE")
            self.assertEqual(plan["nextOwner"], "CMO")
            self.assertEqual(plan["gateOwner"], "CPO")
            self.assertIn("COO", plan["participantRoles"])
            self.assertIn("upstreamArtifact:market-report", plan["requiredInputs"])

    def test_workflow_engine_step_records_phase_result_for_current_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "engine-discovery.md")
            create_run(root, run_id="engine-phase-run", task="engine phase", reference_evidence=_reference_evidence())

            report = run_workflow_engine_step(
                root,
                run_id="engine-phase-run",
                artifact_refs=[artifact_ref],
                summary="engine discovery done",
            )

            self.assertTrue(report["executed"])
            self.assertEqual(report["action"], "record-phase-result")
            self.assertEqual(report["after"]["nextAction"], "approve-gate")
            phase_file = root / "docs" / "runs" / "engine-phase-run" / "phase-results" / "discovery.json"
            self.assertTrue(phase_file.exists())

    def test_workflow_engine_step_requires_human_gate_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "engine-gate.md")
            create_run(root, run_id="engine-gate-run", task="engine gate", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="engine-gate-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )

            blocked = run_workflow_engine_step(root, run_id="engine-gate-run")
            approved = run_workflow_engine_step(
                root,
                run_id="engine-gate-run",
                approved_by="CEOChiefOfStaff",
            )

            self.assertFalse(blocked["executed"])
            self.assertIn("approved_by is required", blocked["blockedReason"])
            self.assertTrue(approved["executed"])
            self.assertEqual(approved["after"]["currentStage"], "INTELLIGENCE")
            self.assertEqual(approved["after"]["nextAction"], "record-phase-result")

    def test_workflow_engine_step_writes_state_and_idempotent_step_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "engine-ledger.md")
            create_run(root, run_id="engine-ledger-run", task="engine ledger", reference_evidence=_reference_evidence())

            report = run_workflow_engine_step(
                root,
                run_id="engine-ledger-run",
                artifact_refs=[artifact_ref],
                summary="engine ledger done",
                step_id="step-001",
            )
            replay = run_workflow_engine_step(
                root,
                run_id="engine-ledger-run",
                artifact_refs=[artifact_ref],
                summary="engine ledger done",
                step_id="step-001",
            )

            run_dir = root / "docs" / "runs" / "engine-ledger-run"
            state = json.loads((run_dir / "workflow-engine-state.json").read_text(encoding="utf-8"))
            ledger = json.loads((run_dir / "workflow-engine-step-ledger.json").read_text(encoding="utf-8"))
            self.assertTrue(report["executed"])
            self.assertTrue(replay["replayed"])
            self.assertEqual(state["currentPlanDigest"], report["afterPlanDigest"])
            self.assertEqual(state["lastStepId"], "step-001")
            self.assertEqual(state["stepCount"], 1)
            self.assertEqual(len(ledger["entries"]), 1)

    def test_workflow_engine_step_blocks_stale_expected_plan_digest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "engine-stale.md")
            create_run(root, run_id="engine-stale-run", task="engine stale", reference_evidence=_reference_evidence())

            report = run_workflow_engine_step(
                root,
                run_id="engine-stale-run",
                artifact_refs=[artifact_ref],
                summary="should not run",
                step_id="stale-step",
                expected_plan_digest="not-current",
            )

            run_dir = root / "docs" / "runs" / "engine-stale-run"
            ledger = json.loads((run_dir / "workflow-engine-step-ledger.json").read_text(encoding="utf-8"))
            phase_file = run_dir / "phase-results" / "discovery.json"
            self.assertFalse(report["executed"])
            self.assertIn("expected_plan_digest", report["blockedReason"])
            self.assertFalse(phase_file.exists())
            self.assertEqual(ledger["entries"][0]["stepId"], "stale-step")

    def test_run_lock_blocks_concurrent_writes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="locked-run", task="lock", reference_evidence=_reference_evidence())
            lock_file = root / "docs" / "runs" / "locked-run" / ".run.lock"
            lock_file.write_text("locked", encoding="utf-8")

            with self.assertRaises(RuntimeError):
                record_phase_result(
                    root,
                    run_id="locked-run",
                    stage="discovery",
                    status="completed",
                    artifact_refs=[artifact_ref],
                    summary="discovery done",
                )

    def test_record_failure_updates_resume_to_rollback_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="failure-run", task="failure", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="failure-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_gate(
                root,
                run_id="failure-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            failure = record_failure(
                root,
                run_id="failure-run",
                stage="intelligence",
                reason="PRD evidence incomplete",
                rollback_to="discovery",
            )
            resume = resume_run(root, run_id="failure-run")
            metadata = json.loads(
                (root / "docs" / "runs" / "failure-run" / "run-metadata.json").read_text()
            )

            self.assertEqual(failure.rollbackTo, "DISCOVERY")
            self.assertEqual(metadata["status"], "blocked")
            self.assertEqual(metadata["currentStage"], "DISCOVERY")
            self.assertEqual(resume["nextAction"], "resolve-failure")
            self.assertEqual(resume["activeFailure"]["reason"], "PRD evidence incomplete")

    def test_resolve_failure_returns_run_to_rollback_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="resolve-run", task="resolve", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="resolve-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_failure(
                root,
                run_id="resolve-run",
                stage="discovery",
                reason="Need more discovery evidence",
            )

            resolution = resolve_failure(
                root,
                run_id="resolve-run",
                resolved_by="CEOChiefOfStaff",
                resolution="Discovery evidence was restored",
            )
            resume = resume_run(root, run_id="resolve-run")
            metadata = json.loads((root / "docs" / "runs" / "resolve-run" / "run-metadata.json").read_text())

            self.assertEqual(resolution.resumeStage, "DISCOVERY")
            self.assertEqual(metadata["status"], "running")
            self.assertEqual(resume["nextAction"], "approve-gate")

    def test_gate_approval_blocks_stage_skips(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="skip-run", task="prove order", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="skip-run",
                stage="discovery",
                status="completed",
                artifact_refs=[_write_artifact(root, "discovery.md")],
                summary="discovery done",
            )

            with self.assertRaises(WorkflowGateError):
                record_gate(
                    root,
                    run_id="skip-run",
                    stage="intelligence",
                    status="approved",
                    approved_by="CEOChiefOfStaff",
                )

    def test_summary_includes_gate_and_artifact_binding(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="summary-run", task="summarize", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="summary-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_gate(
                root,
                run_id="summary-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            summary_file = summarize_run(root, run_id="summary-run")

            summary = summary_file.read_text(encoding="utf-8")
            self.assertIn("TriDev Run Summary - summary-run", summary)
            self.assertIn("DISCOVERY: approved", summary)
            self.assertIn("DISCOVERY: completed", summary)
            self.assertIn("digest=", summary)

    def test_validate_run_recomputes_artifact_digest_and_accepts_ordered_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="valid-run", task="validate", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="valid-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_gate(
                root,
                run_id="valid-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            report = validate_run(root, run_id="valid-run")

            self.assertTrue(report["valid"])
            self.assertEqual(report["issues"], [])

    def test_validate_run_reports_missing_reference_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="invalid-run", task="validate")
            record_phase_result(
                root,
                run_id="invalid-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )

            report = validate_run(root, run_id="invalid-run")

            self.assertFalse(report["valid"])
            self.assertEqual(report["issues"][0]["code"], "missing-reference-evidence")

    def test_validate_run_reports_missing_artifact_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="missing-artifact-run", task="validate", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="missing-artifact-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            (root / artifact_ref).unlink()

            report = validate_run(root, run_id="missing-artifact-run")

            self.assertFalse(report["valid"])
            self.assertTrue(any(issue["code"] == "artifact-missing" for issue in report["issues"]))

    def test_generate_delivery_manifest_strict_ready_for_complete_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="delivery-run", task="deliver", reference_evidence=_reference_evidence())
            for stage in TRIDEV_STAGE_CHAIN:
                artifact_ref = _write_artifact(root, f"{stage.lower()}.md")
                record_phase_result(
                    root,
                    run_id="delivery-run",
                    stage=stage,
                    status="completed",
                    artifact_refs=[artifact_ref],
                    summary=f"{stage} done",
                )
                record_gate(
                    root,
                    run_id="delivery-run",
                    stage=stage,
                    status="approved",
                    approved_by="CEOChiefOfStaff",
                )

            manifest_file = generate_delivery_manifest(root, run_id="delivery-run", strict=True)

            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            self.assertEqual(manifest["readinessStatus"], "ready")
            self.assertEqual(manifest["missingStages"], [])
            self.assertTrue(manifest["validation"]["valid"])

    def test_create_release_bundle_contains_run_evidence_and_source_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="bundle-run", task="bundle", reference_evidence=_reference_evidence())
            for stage in TRIDEV_STAGE_CHAIN:
                artifact_ref = _write_artifact(root, f"{stage.lower()}.md")
                record_phase_result(
                    root,
                    run_id="bundle-run",
                    stage=stage,
                    status="completed",
                    artifact_refs=[artifact_ref],
                    summary=f"{stage} done",
                )
                record_gate(
                    root,
                    run_id="bundle-run",
                    stage=stage,
                    status="approved",
                    approved_by="CEOChiefOfStaff",
                )

            release_file = create_release_bundle(root, run_id="bundle-run")

            self.assertTrue(release_file.exists())
            with zipfile.ZipFile(release_file) as archive:
                names = set(archive.namelist())
            self.assertIn("run/delivery-manifest.json", names)
            self.assertIn("run/validation-report.json", names)
            self.assertIn("run/release-file-manifest.json", names)
            self.assertIn("run/workflow-summary.md", names)
            self.assertIn("run/events.jsonl", names)
            self.assertIn("source-artifacts/docs/discovery.md", names)
            self.assertTrue((root / "docs" / "runs" / "bundle-run" / "artifacts" / "release.sha256").exists())

    def test_verify_release_bundle_accepts_intact_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="verify-run", task="verify", reference_evidence=_reference_evidence())
            for stage in TRIDEV_STAGE_CHAIN:
                artifact_ref = _write_artifact(root, f"{stage.lower()}.md")
                record_phase_result(
                    root,
                    run_id="verify-run",
                    stage=stage,
                    status="completed",
                    artifact_refs=[artifact_ref],
                    summary=f"{stage} done",
                )
                record_gate(
                    root,
                    run_id="verify-run",
                    stage=stage,
                    status="approved",
                    approved_by="CEOChiefOfStaff",
                )
            create_release_bundle(root, run_id="verify-run")

            report = verify_release_bundle(root, run_id="verify-run")

            self.assertTrue(report["valid"])
            self.assertEqual(report["issues"], [])

    def test_generate_run_index_lists_blocked_and_ready_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="blocked-index-run", task="blocked", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="blocked-index-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_failure(
                root,
                run_id="blocked-index-run",
                stage="discovery",
                reason="blocked for index",
            )
            create_run(root, run_id="ready-index-run", task="ready", reference_evidence=_reference_evidence())
            for stage in TRIDEV_STAGE_CHAIN:
                stage_artifact_ref = _write_artifact(root, f"ready-{stage.lower()}.md")
                record_phase_result(
                    root,
                    run_id="ready-index-run",
                    stage=stage,
                    status="completed",
                    artifact_refs=[stage_artifact_ref],
                    summary=f"{stage} done",
                )
                record_gate(
                    root,
                    run_id="ready-index-run",
                    stage=stage,
                    status="approved",
                    approved_by="CEOChiefOfStaff",
                )
            create_release_bundle(root, run_id="ready-index-run")

            index_file = generate_run_index(root)
            index = json.loads(index_file.read_text(encoding="utf-8"))
            entries = {item["runId"]: item for item in index["runs"]}

            self.assertTrue(entries["blocked-index-run"]["blocked"])
            self.assertTrue(entries["ready-index-run"]["releaseReady"])
            self.assertTrue(entries["ready-index-run"]["hasReleaseBundle"])

    def test_create_release_bundle_blocks_incomplete_strict_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "discovery.md")
            create_run(root, run_id="blocked-bundle-run", task="bundle", reference_evidence=_reference_evidence())
            record_phase_result(
                root,
                run_id="blocked-bundle-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            record_gate(
                root,
                run_id="blocked-bundle-run",
                stage="discovery",
                status="approved",
                approved_by="CEOChiefOfStaff",
            )

            with self.assertRaises(WorkflowGateError):
                create_release_bundle(root, run_id="blocked-bundle-run")


if __name__ == "__main__":
    unittest.main()
