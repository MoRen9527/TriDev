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
    build_run_continue_summary,
    create_run,
    create_release_bundle,
    generate_executor_brief,
    generate_knowledge_bundle,
    generate_machine_playbook,
    generate_prompt_context,
    generate_run_index,
    generate_role_adapters,
    generate_role_work_plan,
    generate_task_plan,
    generate_delivery_manifest,
    generate_workflow_engine_plan,
    get_run_status,
    normalize_stage,
    record_failure,
    record_gate,
    record_phase_result,
    resolve_latest_active_run,
    record_stage_review,
    resolve_failure,
    resume_run,
    run_task_executor_step,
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


def _write_support_config(root: Path, support_root: Path) -> None:
    (root / "tridev.config.json").write_text(
        json.dumps(
            {
                "schemaVersion": SCHEMA_VERSION,
                "defaultMode": "copilot-local",
                "supportRoot": str(support_root),
                "stageArtifactTypes": {},
                "allowedArtifactTypes": [
                    "generic",
                    "reference-evidence",
                    "knowledge-bundle",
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
                ],
                "gateOwnerDefaults": {},
                "enginePolicy": {
                    "autoExecutableActions": ["record-phase-result"],
                    "manualApprovalActions": ["approve-gate", "resolve-failure"],
                    "manualReleaseActions": ["create-release-bundle"],
                },
            }
        ),
        encoding="utf-8",
    )


def _stage_gate_approver(stage: str) -> str:
    return {
        "discovery": "ChiefProductOfficer",
        "intelligence": "CPO",
        "designing": "CTO",
        "coding": "CTO",
        "verify-integration": "CTO",
        "redteam": "CTO",
        "qa": "CTO",
        "deployment": "CTO",
        "assurance": "CTO",
        "delivery": "ChiefProductOfficer",
    }[stage.strip().lower()]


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


def _advance_to_stage(root: Path, run_id: str, target_stage: str) -> None:
    for stage in TRIDEV_STAGE_CHAIN:
        if stage == target_stage:
            break
        _complete_stage(root, run_id, stage, f"{stage.lower()}-advance.md")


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
            self.assertEqual(state.workMode, "new")
            metadata = json.loads((root / "docs" / "runs" / "demo-run" / "run-metadata.json").read_text())
            reference = json.loads(
                (root / "docs" / "runs" / "demo-run" / "reference-evidence.json").read_text()
            )
            self.assertEqual(metadata["status"], "pending")
            self.assertEqual(metadata["workMode"], "new")
            self.assertEqual(metadata["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(reference["license"], "MIT")
            self.assertEqual(reference["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(reference["capabilityMapping"], ["gate"])
            events = (root / "docs" / "runs" / "demo-run" / "events.jsonl").read_text(
                encoding="utf-8"
            )
            self.assertIn("run_created", events)

    def test_create_run_writes_workflow_state_and_session_brief(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(
                root,
                run_id="state-run",
                task="state sync",
                work_mode="evolve",
                reference_evidence=_reference_evidence(),
            )

            run_dir = root / "docs" / "runs" / "state-run"
            workflow_state = json.loads((run_dir / "workflow-state.json").read_text(encoding="utf-8"))
            latest_snapshot = json.loads((run_dir / "workflow-history" / "latest.json").read_text(encoding="utf-8"))
            session_brief = (run_dir / "SESSION_BRIEF.md").read_text(encoding="utf-8")

            self.assertEqual(workflow_state["workflowMode"], "evolve")
            self.assertEqual(workflow_state["currentStage"], "DISCOVERY")
            self.assertEqual(workflow_state["nextAction"], "record-phase-result")
            self.assertEqual(workflow_state["businessOwner"], "ChiefProductOfficer")
            self.assertEqual(workflow_state["moduleExecutor"], "TriDev")
            self.assertEqual(latest_snapshot["workflowMode"], "evolve")
            self.assertIn("SESSION BRIEF - state-run", session_brief)
            self.assertIn("workMode: evolve", session_brief)
            self.assertTrue((run_dir / "machine-playbook.json").exists())
            self.assertTrue((run_dir / "role-work-plan.json").exists())
            self.assertTrue((run_dir / "role-adapters.json").exists())
            self.assertTrue((run_dir / "executor-brief.json").exists())
            self.assertTrue((run_dir / "knowledge-bundle.json").exists())
            self.assertTrue((run_dir / "host-prompt-context.json").exists())
            self.assertTrue((run_dir / "coding-task-plan.json").exists())
            self.assertTrue((run_dir / "coding-task-ledger.json").exists())

    def test_create_run_uses_configured_support_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "TriDev"
            support_root = Path(temp_dir) / "TriMetaverse" / "TriDev-copilot-host-assets"
            root.mkdir(parents=True, exist_ok=True)
            _write_support_config(root, support_root)

            create_run(root, run_id="support-run", task="support path", reference_evidence=_reference_evidence())

            run_dir = support_root / "docs" / "runs" / "support-run"
            self.assertTrue((run_dir / "run-metadata.json").exists())
            self.assertTrue((run_dir / "workflow-state.json").exists())
            index_file = generate_run_index(root)
            self.assertEqual(index_file, support_root / "docs" / "runs" / "index.json")

    def test_resolve_latest_active_run_prefers_most_recent_non_completed_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            create_run(root, run_id="older-run", task="older", reference_evidence=_reference_evidence())
            create_run(root, run_id="latest-run", task="latest", reference_evidence=_reference_evidence())

            self.assertEqual(resolve_latest_active_run(root), "latest-run")

    def test_build_run_continue_summary_prepares_runtime_bundle_for_latest_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            create_run(root, run_id="continue-run", task="continue me", reference_evidence=_reference_evidence())

            payload = build_run_continue_summary(root)

            self.assertEqual(payload["runId"], "continue-run")
            self.assertEqual(payload["resolvedRunId"], "continue-run")
            self.assertEqual(payload["resolvedBy"], "latest-active-run")
            self.assertEqual(payload["currentStage"], "DISCOVERY")
            self.assertEqual(payload["nextAction"], "record-phase-result")
            prepared = payload["preparedFiles"]
            self.assertTrue(Path(prepared["knowledgeBundlePath"]).exists())
            self.assertTrue(Path(prepared["promptContextPath"]).exists())
            self.assertTrue(Path(prepared["roleWorkPlanPath"]).exists())
            self.assertTrue(Path(prepared["roleAdaptersPath"]).exists())
            self.assertTrue(Path(prepared["taskPlanPath"]).exists())

    def test_playbook_role_work_plan_and_executor_brief_capture_current_stage_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="role-run", task="role work", reference_evidence=_reference_evidence())

            playbook_file = generate_machine_playbook(root, run_id="role-run")
            role_plan_file = generate_role_work_plan(root, run_id="role-run")
            role_adapters_file = generate_role_adapters(root, run_id="role-run")
            executor_brief_file = generate_executor_brief(root, run_id="role-run")
            knowledge_bundle_file = generate_knowledge_bundle(root, run_id="role-run")
            prompt_context_file = generate_prompt_context(root, run_id="role-run")
            task_plan_file = generate_task_plan(root, run_id="role-run")
            playbook = json.loads(playbook_file.read_text(encoding="utf-8"))
            role_plan = json.loads(role_plan_file.read_text(encoding="utf-8"))
            role_adapters = json.loads(role_adapters_file.read_text(encoding="utf-8"))
            executor_brief = json.loads(executor_brief_file.read_text(encoding="utf-8"))
            knowledge_bundle = json.loads(knowledge_bundle_file.read_text(encoding="utf-8"))
            prompt_context = json.loads(prompt_context_file.read_text(encoding="utf-8"))
            task_plan = json.loads(task_plan_file.read_text(encoding="utf-8"))

            self.assertEqual(playbook["currentStage"], "DISCOVERY")
            self.assertEqual(playbook["phaseChain"][0]["key"], "DISCOVERY")
            self.assertIn("research", playbook["stageMappings"][0]["superDevReferenceStages"])
            self.assertEqual(role_plan["stages"][0]["businessOwner"], "ChiefProductOfficer")
            self.assertEqual(role_plan["stages"][0]["actingOwner"], "ChiefProductOfficer")
            self.assertEqual(role_plan["stages"][0]["moduleExecutor"], "TriDev")
            self.assertTrue(any(item["responsibility"] == "module-executor" for item in role_plan["stages"][0]["roleAssignments"]))
            self.assertEqual(role_adapters["stage"], "DISCOVERY")
            self.assertEqual(role_adapters["nextAction"], "record-phase-result")
            self.assertTrue(any(item["adapterType"] == "module-executor" for item in role_adapters["adapters"]))
            acting_owner_adapter = next(item for item in role_adapters["adapters"] if item["adapterType"] == "acting-owner")
            self.assertEqual(acting_owner_adapter["recommendedCommand"], "python -m tridev.cli phase --root . --run-id <run-id> --stage DISCOVERY --status completed --artifact <path> --artifact-type reference-evidence --summary \"DISCOVERY reference-evidence captured\"")
            self.assertEqual(acting_owner_adapter["executionAdapter"]["subcommand"], "phase")
            self.assertEqual(acting_owner_adapter["executionAdapter"]["action"], "record-phase-result")
            self.assertEqual(acting_owner_adapter["executionAdapter"]["artifactType"], "reference-evidence")
            self.assertEqual(acting_owner_adapter["executionAdapter"]["role"], "ChiefProductOfficer")
            self.assertEqual(acting_owner_adapter["executionAdapter"]["inputTemplates"][0]["flag"], "--artifact")
            gate_owner_adapter = next(item for item in role_adapters["adapters"] if item["adapterType"] == "gate-owner")
            self.assertEqual(gate_owner_adapter["executionAdapter"]["subcommand"], "gate")
            self.assertEqual(gate_owner_adapter["executionAdapter"]["role"], "ChiefProductOfficer")
            self.assertIn("ChiefProductOfficer", gate_owner_adapter["executionAdapter"]["args"])
            self.assertEqual(executor_brief["currentStage"], "DISCOVERY")
            self.assertEqual(executor_brief["businessOwner"], "ChiefProductOfficer")
            self.assertEqual(executor_brief["moduleExecutor"], "TriDev")
            self.assertIn("artifact:reference-evidence", executor_brief["requiredInputs"])
            self.assertEqual(executor_brief["knowledgeBundlePath"], "docs\\runs\\role-run\\knowledge-bundle.json")
            self.assertEqual(executor_brief["promptContextPath"], "docs\\runs\\role-run\\host-prompt-context.json")
            self.assertIn("docs\\runs\\role-run\\workflow-state.json", knowledge_bundle["readOrder"])
            self.assertEqual(prompt_context["currentStage"], "DISCOVERY")
            self.assertEqual(prompt_context["knowledgeBundlePath"], "docs\\runs\\role-run\\knowledge-bundle.json")
            self.assertEqual(prompt_context["referenceEvidence"]["vendorPath"], "TriDev/vendor/super-dev")
            self.assertEqual(task_plan["stage"], "DISCOVERY")
            self.assertEqual(task_plan["progress"]["total"], 3)
            self.assertTrue(task_plan["executable"])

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
                approved_by="ChiefProductOfficer",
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
                approved_by="ChiefProductOfficer",
            )
            second_gate = record_gate(
                root,
                run_id="idempotent-run",
                stage="discovery",
                status="approved",
                approved_by="ChiefProductOfficer",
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
                approved_by="ChiefProductOfficer",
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
            self.assertEqual(plan["nextOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["gateOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["businessOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["actingOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["moduleExecutor"], "TriDev")
            self.assertEqual(plan["requiredArtifactType"], "reference-evidence")
            self.assertEqual(plan["executionMode"], "auto")
            self.assertTrue(plan["canAutoExecute"])
            self.assertTrue(plan["planDigest"])
            self.assertIn("CEO", plan["participantRoles"])
            self.assertIn("CTO", plan["participantRoles"])
            self.assertIn("research", plan["superDevReferenceStages"])
            self.assertIn("upstreamArtifact:reference-evidence", plan["requiredInputs"])
            self.assertIn("artifact:reference-evidence", plan["requiredInputs"])
            self.assertEqual(plan["stagePlan"][0]["stage"], "DISCOVERY")
            self.assertEqual(plan["stagePlan"][0]["businessOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["stagePlan"][0]["actingOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["stagePlan"][0]["gateOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["stagePlan"][1]["owner"], "ChiefProductOfficer")
            self.assertEqual(plan["stagePlan"][1]["gateOwner"], "ChiefProductOfficer")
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
                approved_by="ChiefProductOfficer",
            )

            plan = json.loads(generate_workflow_engine_plan(root, run_id="engine-owner-run").read_text(encoding="utf-8"))

            self.assertEqual(plan["currentStage"], "INTELLIGENCE")
            self.assertEqual(plan["nextOwner"], "ChiefProductOfficer")
            self.assertEqual(plan["gateOwner"], "ChiefProductOfficer")
            self.assertIn("ChiefOperatingOfficer", plan["participantRoles"])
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
                approved_by="ChiefProductOfficer",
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

    def test_task_executor_advances_coding_stage_after_all_tasks_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="coding-task-run", task="coding executor", reference_evidence=_reference_evidence())
            _advance_to_stage(root, "coding-task-run", "CODING")

            task_plan = json.loads(generate_task_plan(root, run_id="coding-task-run").read_text(encoding="utf-8"))
            task_ids = [task["taskId"] for task in task_plan["tasks"]]
            first_artifact = _write_artifact(root, "coding-scope.md")
            second_artifact_path = root / "src" / "coding_impl.py"
            second_artifact_path.parent.mkdir(parents=True, exist_ok=True)
            second_artifact_path.write_text("print('coding')\n", encoding="utf-8")
            second_artifact = "src/coding_impl.py"
            third_artifact = _write_artifact(root, "coding-summary.md")

            first = run_task_executor_step(
                root,
                run_id="coding-task-run",
                task_id=task_ids[0],
                status="completed",
                artifact_refs=[first_artifact],
                summary="scope source paths",
            )
            second = run_task_executor_step(
                root,
                run_id="coding-task-run",
                task_id=task_ids[1],
                status="completed",
                artifact_refs=[second_artifact],
                summary="implemented source changes",
            )
            third = run_task_executor_step(
                root,
                run_id="coding-task-run",
                task_id=task_ids[2],
                status="completed",
                artifact_refs=[third_artifact],
                summary="captured coding evidence",
            )

            status = get_run_status(root, run_id="coding-task-run")
            phase_file = root / "docs" / "runs" / "coding-task-run" / "phase-results" / "coding.json"
            ledger = json.loads((root / "docs" / "runs" / "coding-task-run" / "coding-task-ledger.json").read_text(encoding="utf-8"))

            self.assertTrue(first["executed"])
            self.assertTrue(second["executed"])
            self.assertTrue(third["executed"])
            self.assertIsNone(first["phaseResult"])
            self.assertIsNone(second["phaseResult"])
            self.assertIsNotNone(third["phaseResult"])
            self.assertTrue(phase_file.exists())
            self.assertEqual(status["currentStage"], "CODING")
            self.assertEqual(status["taskPlanPath"], "docs\\runs\\coding-task-run\\coding-task-plan.json")
            self.assertEqual(status["machinePlaybookPath"], "docs\\runs\\coding-task-run\\machine-playbook.json")
            self.assertEqual(status["roleAdaptersPath"], "docs\\runs\\coding-task-run\\role-adapters.json")
            self.assertEqual(status["nextAction"], "approve-gate")
            self.assertEqual(len(ledger["entries"]), 3)

    def test_task_executor_blocks_dependency_skips(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="coding-task-blocked", task="coding executor blocked", reference_evidence=_reference_evidence())
            _advance_to_stage(root, "coding-task-blocked", "CODING")

            task_plan = json.loads(generate_task_plan(root, run_id="coding-task-blocked").read_text(encoding="utf-8"))
            blocked = run_task_executor_step(
                root,
                run_id="coding-task-blocked",
                task_id=task_plan["tasks"][1]["taskId"],
                status="completed",
                artifact_refs=[_write_artifact(root, "blocked.md")],
                summary="cannot skip dependency",
            )

            self.assertFalse(blocked["executed"])
            self.assertIn("dependency", blocked["blockedReason"])

    def test_task_executor_blocks_artifacts_outside_allowed_scope(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="coding-task-scope", task="coding executor scope", reference_evidence=_reference_evidence())
            _advance_to_stage(root, "coding-task-scope", "CODING")
            outside = root / "outside.txt"
            outside.write_text("outside\n", encoding="utf-8")

            task_plan = json.loads(generate_task_plan(root, run_id="coding-task-scope").read_text(encoding="utf-8"))
            blocked = run_task_executor_step(
                root,
                run_id="coding-task-scope",
                task_id=task_plan["tasks"][0]["taskId"],
                status="completed",
                artifact_refs=["outside.txt"],
                summary="outside scope",
            )

            self.assertFalse(blocked["executed"])
            self.assertIn("outside the allowed task scope", blocked["blockedReason"])

    def test_task_executor_records_verify_command_results(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="verify-hook-run", task="verify hook", reference_evidence=_reference_evidence())
            artifact_ref = _write_artifact(root, "verify-hook.md")

            task_plan = json.loads(generate_task_plan(root, run_id="verify-hook-run").read_text(encoding="utf-8"))
            report = run_task_executor_step(
                root,
                run_id="verify-hook-run",
                task_id=task_plan["tasks"][0]["taskId"],
                status="completed",
                artifact_refs=[artifact_ref],
                summary="verified discovery input",
                verify_commands=['python -c "print(\'ok\')"'],
            )

            self.assertTrue(report["executed"])
            self.assertEqual(report["verifyResults"][0]["exitCode"], 0)
            self.assertIn("ok", report["verifyResults"][0]["stdout"])
            self.assertEqual(report["changedFiles"], ["docs/verify-hook.md"])
            self.assertTrue(report["gitDiffDigest"])

    def test_task_executor_blocks_failed_verify_command(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="verify-fail-run", task="verify fail", reference_evidence=_reference_evidence())
            artifact_ref = _write_artifact(root, "verify-fail.md")

            task_plan = json.loads(generate_task_plan(root, run_id="verify-fail-run").read_text(encoding="utf-8"))
            report = run_task_executor_step(
                root,
                run_id="verify-fail-run",
                task_id=task_plan["tasks"][0]["taskId"],
                status="completed",
                artifact_refs=[artifact_ref],
                summary="verify should fail",
                verify_commands=['python -c "import sys; sys.exit(1)"'],
            )

            self.assertFalse(report["executed"])
            self.assertIn("verify command failed", report["blockedReason"])
            self.assertEqual(report["verifyResults"][0]["exitCode"], 1)

    def test_gate_blocks_when_bound_artifact_changes_after_phase_result(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            artifact_ref = _write_artifact(root, "stale-binding.md")
            create_run(root, run_id="stale-gate-run", task="stale gate", reference_evidence=_reference_evidence())

            record_phase_result(
                root,
                run_id="stale-gate-run",
                stage="discovery",
                status="completed",
                artifact_refs=[artifact_ref],
                summary="discovery done",
            )
            (root / "docs" / "stale-binding.md").write_text("# stale-binding.md\nupdated\n", encoding="utf-8")

            with self.assertRaises(WorkflowGateError):
                record_gate(
                    root,
                    run_id="stale-gate-run",
                    stage="discovery",
                    status="approved",
                    approved_by="ChiefProductOfficer",
                )

    def test_task_executor_requeues_failed_verify_with_remaining_budget(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="retry-queued-run", task="retry queue", reference_evidence=_reference_evidence())
            _advance_to_stage(root, "retry-queued-run", "CODING")
            artifact_ref = _write_artifact(root, "retry-queued.md")

            task_plan = json.loads(generate_task_plan(root, run_id="retry-queued-run").read_text(encoding="utf-8"))
            report = run_task_executor_step(
                root,
                run_id="retry-queued-run",
                task_id=task_plan["tasks"][0]["taskId"],
                status="completed",
                artifact_refs=[artifact_ref],
                summary="should retry",
                verify_commands=['python -c "import sys; sys.exit(1)"'],
            )

            self.assertFalse(report["executed"])
            self.assertTrue(report["requeued"])
            self.assertEqual(report["entry"]["status"], "pending")
            self.assertEqual(report["entry"]["failureCount"], 1)
            self.assertEqual(report["entry"]["retryState"], "queued")
            self.assertEqual(report["afterPlan"]["tasks"][0]["status"], "pending")
            self.assertEqual(report["afterPlan"]["tasks"][0]["failureCount"], 1)

    def test_task_executor_blocks_after_retry_budget_exhausted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="retry-blocked-run", task="retry block", reference_evidence=_reference_evidence())
            artifact_ref = _write_artifact(root, "retry-blocked.md")

            task_plan = json.loads(generate_task_plan(root, run_id="retry-blocked-run").read_text(encoding="utf-8"))
            report = run_task_executor_step(
                root,
                run_id="retry-blocked-run",
                task_id=task_plan["tasks"][0]["taskId"],
                status="completed",
                artifact_refs=[artifact_ref],
                summary="should block",
                verify_commands=['python -c "import sys; sys.exit(1)"'],
            )

            status = get_run_status(root, run_id="retry-blocked-run")
            self.assertFalse(report["executed"])
            self.assertFalse(report["requeued"])
            self.assertEqual(report["entry"]["status"], "blocked")
            self.assertEqual(report["entry"]["retryState"], "exhausted")
            self.assertEqual(status["status"], "blocked")
            self.assertIn("exhausted failure budget", status["activeFailure"]["reason"])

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
                approved_by="ChiefProductOfficer",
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

    def test_review_state_blocks_and_then_reopens_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="review-run", task="review", reference_evidence=_reference_evidence())

            blocked = record_stage_review(
                root,
                run_id="review-run",
                review_type="baseline",
                status="revision_requested",
                comment="需要补 baseline 证据",
                reviewed_by="ChiefProductOfficer",
            )
            blocked_status = get_run_status(root, run_id="review-run")

            self.assertEqual(blocked["stage"], "DISCOVERY")
            self.assertEqual(blocked_status["status"], "blocked")
            self.assertEqual(blocked_status["currentStage"], "DISCOVERY")
            self.assertEqual(blocked_status["reviewBlockers"][0]["reviewType"], "baseline")

            record_stage_review(
                root,
                run_id="review-run",
                review_type="baseline",
                status="confirmed",
                comment="baseline 已确认",
                reviewed_by="ChiefProductOfficer",
            )
            reopened_status = get_run_status(root, run_id="review-run")

            self.assertEqual(reopened_status["status"], "running")
            self.assertEqual(reopened_status["reviewBlockers"], [])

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
                    approved_by="ChiefProductOfficer",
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
                approved_by="ChiefProductOfficer",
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
                approved_by="ChiefProductOfficer",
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
                    approved_by=_stage_gate_approver(stage.lower()),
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
            record_stage_review(
                root,
                run_id="bundle-run",
                review_type="baseline",
                status="confirmed",
                comment="baseline ok",
                reviewed_by="ChiefProductOfficer",
            )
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
                    approved_by=_stage_gate_approver(stage.lower()),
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
            self.assertIn("run/workflow-state.json", names)
            self.assertIn("run/workflow-history/latest.json", names)
            self.assertIn("run/machine-playbook.json", names)
            self.assertIn("run/role-work-plan.json", names)
            self.assertIn("run/role-adapters.json", names)
            self.assertIn("run/executor-brief.json", names)
            self.assertIn("run/host-prompt-context.json", names)
            self.assertIn("run/coding-task-plan.json", names)
            self.assertIn("run/coding-task-ledger.json", names)
            self.assertIn("run/SESSION_BRIEF.md", names)
            self.assertIn("run/review-state/baseline-confirmation.json", names)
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
                    approved_by=_stage_gate_approver(stage.lower()),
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
                    approved_by=_stage_gate_approver(stage.lower()),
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
                approved_by="ChiefProductOfficer",
            )

            with self.assertRaises(WorkflowGateError):
                create_release_bundle(root, run_id="blocked-bundle-run")


if __name__ == "__main__":
    unittest.main()
