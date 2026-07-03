from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .host_runtime import (
    generate_host_runtime_probe,
    generate_host_usage_profile,
    list_supported_hosts,
)
from .workflow import (
    ReferenceEvidence,
    build_run_continue_summary,
    create_run,
    create_release_bundle,
    generate_delivery_manifest,
    generate_executor_brief,
    generate_knowledge_bundle,
    generate_machine_playbook,
    generate_prompt_context,
    generate_run_index,
    generate_role_adapters,
    generate_role_work_plan,
    generate_task_plan,
    generate_workflow_engine_plan,
    get_run_status,
    load_config,
    record_failure,
    record_gate,
    record_phase_result,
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tridev-run")
    subparsers = parser.add_subparsers(dest="command", required=True)

    start_parser = subparsers.add_parser("start")
    start_parser.add_argument("--root", default=".")
    start_parser.add_argument("--run-id")
    start_parser.add_argument("--task", required=True)
    start_parser.add_argument("--mode", default="copilot-local")
    start_parser.add_argument("--work-mode", default="new")
    start_parser.add_argument("--branch-id", default="main")
    start_parser.add_argument("--upstream")
    start_parser.add_argument("--reference-path")
    start_parser.add_argument("--vendor-path")
    start_parser.add_argument("--license", default="")
    start_parser.add_argument("--commit", default="")
    start_parser.add_argument("--capability", action="append", default=[])
    start_parser.add_argument("--exclusion", action="append", default=[])

    config_parser = subparsers.add_parser("init-config")
    config_parser.add_argument("--root", default=".")
    config_parser.add_argument("--overwrite", action="store_true")

    show_config_parser = subparsers.add_parser("show-config")
    show_config_parser.add_argument("--root", default=".")

    gate_parser = subparsers.add_parser("gate")
    gate_parser.add_argument("--root", default=".")
    gate_parser.add_argument("--run-id", required=True)
    gate_parser.add_argument("--stage", required=True)
    gate_parser.add_argument("--status", required=True)
    gate_parser.add_argument("--approved-by", default="")
    gate_parser.add_argument("--artifact", action="append", default=[])
    gate_parser.add_argument("--artifact-type", default="")
    gate_parser.add_argument("--comments", default="")
    gate_parser.add_argument("--force", action="store_true")

    next_parser = subparsers.add_parser("next")
    next_parser.add_argument("--root", default=".")
    next_parser.add_argument("--run-id", default="")

    continue_parser = subparsers.add_parser("continue")
    continue_parser.add_argument("--root", default=".")
    continue_parser.add_argument("--run-id", default="")

    failure_parser = subparsers.add_parser("failure")
    failure_parser.add_argument("--root", default=".")
    failure_parser.add_argument("--run-id", required=True)
    failure_parser.add_argument("--stage", required=True)
    failure_parser.add_argument("--reason", required=True)
    failure_parser.add_argument("--rollback-to", default="")
    failure_parser.add_argument("--severity", default="blocking")

    resolve_parser = subparsers.add_parser("resolve-failure")
    resolve_parser.add_argument("--root", default=".")
    resolve_parser.add_argument("--run-id", required=True)
    resolve_parser.add_argument("--resolved-by", required=True)
    resolve_parser.add_argument("--resolution", required=True)

    phase_parser = subparsers.add_parser("phase")
    phase_parser.add_argument("--root", default=".")
    phase_parser.add_argument("--run-id", required=True)
    phase_parser.add_argument("--stage", required=True)
    phase_parser.add_argument("--status", required=True)
    phase_parser.add_argument("--artifact", action="append", default=[])
    phase_parser.add_argument("--artifact-type", default="")
    phase_parser.add_argument("--summary", required=True)
    phase_parser.add_argument("--branch-id", default="")

    summary_parser = subparsers.add_parser("summary")
    summary_parser.add_argument("--root", default=".")
    summary_parser.add_argument("--run-id", required=True)

    status_parser = subparsers.add_parser("status")
    status_parser.add_argument("--root", default=".")
    status_parser.add_argument("--run-id", required=True)

    host_list_parser = subparsers.add_parser("host-list")
    host_list_parser.add_argument("--root", default=".")

    host_profile_parser = subparsers.add_parser("host-profile")
    host_profile_parser.add_argument("--root", default=".")
    host_profile_parser.add_argument("--host", required=True)

    host_probe_parser = subparsers.add_parser("host-probe")
    host_probe_parser.add_argument("--root", default=".")
    host_probe_parser.add_argument("--host", required=True)

    prompt_context_parser = subparsers.add_parser("prompt-context")
    prompt_context_parser.add_argument("--root", default=".")
    prompt_context_parser.add_argument("--run-id", required=True)

    knowledge_bundle_parser = subparsers.add_parser("knowledge-bundle")
    knowledge_bundle_parser.add_argument("--root", default=".")
    knowledge_bundle_parser.add_argument("--run-id", required=True)

    playbook_parser = subparsers.add_parser("playbook")
    playbook_parser.add_argument("--root", default=".")
    playbook_parser.add_argument("--run-id", required=True)

    role_plan_parser = subparsers.add_parser("role-plan")
    role_plan_parser.add_argument("--root", default=".")
    role_plan_parser.add_argument("--run-id", required=True)

    role_adapters_parser = subparsers.add_parser("role-adapters")
    role_adapters_parser.add_argument("--root", default=".")
    role_adapters_parser.add_argument("--run-id", required=True)

    executor_brief_parser = subparsers.add_parser("executor-brief")
    executor_brief_parser.add_argument("--root", default=".")
    executor_brief_parser.add_argument("--run-id", required=True)

    task_plan_parser = subparsers.add_parser("task-plan")
    task_plan_parser.add_argument("--root", default=".")
    task_plan_parser.add_argument("--run-id", required=True)
    task_plan_parser.add_argument("--stage", default="")

    task_step_parser = subparsers.add_parser("task-step")
    task_step_parser.add_argument("--root", default=".")
    task_step_parser.add_argument("--run-id", required=True)
    task_step_parser.add_argument("--task-id", required=True)
    task_step_parser.add_argument("--status", required=True)
    task_step_parser.add_argument("--artifact", action="append", default=[])
    task_step_parser.add_argument("--summary", default="")
    task_step_parser.add_argument("--stage", default="")
    task_step_parser.add_argument("--notes", default="")
    task_step_parser.add_argument("--verify-command", action="append", default=[])

    resume_parser = subparsers.add_parser("resume")
    resume_parser.add_argument("--root", default=".")
    resume_parser.add_argument("--run-id", required=True)

    review_parser = subparsers.add_parser("review")
    review_parser.add_argument("--root", default=".")
    review_parser.add_argument("--run-id", required=True)
    review_parser.add_argument("--type", required=True)
    review_parser.add_argument("--status", required=True)
    review_parser.add_argument("--comment", default="")
    review_parser.add_argument("--reviewed-by", default="")

    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("--root", default=".")
    validate_parser.add_argument("--run-id", required=True)

    index_parser = subparsers.add_parser("index")
    index_parser.add_argument("--root", default=".")

    manifest_parser = subparsers.add_parser("manifest")
    manifest_parser.add_argument("--root", default=".")
    manifest_parser.add_argument("--run-id", required=True)
    manifest_parser.add_argument("--strict", action="store_true")

    bundle_parser = subparsers.add_parser("bundle")
    bundle_parser.add_argument("--root", default=".")
    bundle_parser.add_argument("--run-id", required=True)
    bundle_parser.add_argument("--draft", action="store_true")

    verify_bundle_parser = subparsers.add_parser("verify-bundle")
    verify_bundle_parser.add_argument("--root", default=".")
    verify_bundle_parser.add_argument("--run-id", required=True)

    engine_plan_parser = subparsers.add_parser("engine-plan")
    engine_plan_parser.add_argument("--root", default=".")
    engine_plan_parser.add_argument("--run-id", required=True)

    engine_step_parser = subparsers.add_parser("engine-step")
    engine_step_parser.add_argument("--root", default=".")
    engine_step_parser.add_argument("--run-id", required=True)
    engine_step_parser.add_argument("--artifact", action="append", default=[])
    engine_step_parser.add_argument("--artifact-type", default="")
    engine_step_parser.add_argument("--summary", default="")
    engine_step_parser.add_argument("--approved-by", default="")
    engine_step_parser.add_argument("--allow-release", action="store_true")
    engine_step_parser.add_argument("--step-id", default="")
    engine_step_parser.add_argument("--expected-plan-digest", default="")
    engine_step_parser.add_argument("--force-plan", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "start":
        evidence = None
        if args.upstream or args.reference_path or args.vendor_path:
            evidence = ReferenceEvidence(
                upstream=args.upstream or "",
                referencePath=args.reference_path or "",
                vendorPath=args.vendor_path or "",
                license=args.license,
                commit=args.commit,
                capabilityMapping=list(args.capability),
                exclusions=list(args.exclusion),
            )
        state = create_run(
            Path(args.root),
            task=args.task,
            mode=args.mode,
            work_mode=args.work_mode,
            branch_id=args.branch_id,
            run_id=args.run_id,
            reference_evidence=evidence,
        )
        print(json.dumps(asdict(state), ensure_ascii=False, indent=2))
        return 0

    if args.command == "init-config":
        config_file = write_default_config(Path(args.root), overwrite=args.overwrite)
        print(str(config_file))
        return 0

    if args.command == "show-config":
        print(json.dumps(load_config(Path(args.root)), ensure_ascii=False, indent=2))
        return 0

    if args.command == "gate":
        entry = record_gate(
            Path(args.root),
            run_id=args.run_id,
            stage=args.stage,
            status=args.status,
            approved_by=args.approved_by,
            artifact_refs=list(args.artifact),
            comments=args.comments,
            enforce_order=not args.force,
            artifact_type=args.artifact_type,
        )
        print(json.dumps(asdict(entry), ensure_ascii=False, indent=2))
        return 0

    if args.command in {"next", "continue"}:
        report = build_run_continue_summary(Path(args.root), run_id=args.run_id)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "failure":
        record = record_failure(
            Path(args.root),
            run_id=args.run_id,
            stage=args.stage,
            reason=args.reason,
            rollback_to=args.rollback_to,
            severity=args.severity,
        )
        print(json.dumps(asdict(record), ensure_ascii=False, indent=2))
        return 0

    if args.command == "resolve-failure":
        record = resolve_failure(
            Path(args.root),
            run_id=args.run_id,
            resolved_by=args.resolved_by,
            resolution=args.resolution,
        )
        print(json.dumps(asdict(record), ensure_ascii=False, indent=2))
        return 0

    if args.command == "phase":
        result = record_phase_result(
            Path(args.root),
            run_id=args.run_id,
            stage=args.stage,
            status=args.status,
            artifact_refs=list(args.artifact),
            summary=args.summary,
            branch_id=args.branch_id,
            artifact_type=args.artifact_type,
        )
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        return 0

    if args.command == "summary":
        summary_file = summarize_run(Path(args.root), run_id=args.run_id)
        print(str(summary_file))
        return 0

    if args.command == "status":
        status = get_run_status(Path(args.root), run_id=args.run_id)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return 0

    if args.command == "host-list":
        print(json.dumps({"hosts": list(list_supported_hosts())}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "host-profile":
        profile_file = generate_host_usage_profile(Path(args.root), host_id=args.host)
        print(str(profile_file))
        return 0

    if args.command == "host-probe":
        probe_file = generate_host_runtime_probe(Path(args.root), host_id=args.host)
        print(str(probe_file))
        return 0

    if args.command == "prompt-context":
        prompt_context_file = generate_prompt_context(Path(args.root), run_id=args.run_id)
        print(str(prompt_context_file))
        return 0

    if args.command == "knowledge-bundle":
        knowledge_bundle_file = generate_knowledge_bundle(Path(args.root), run_id=args.run_id)
        print(str(knowledge_bundle_file))
        return 0

    if args.command == "playbook":
        playbook_file = generate_machine_playbook(Path(args.root), run_id=args.run_id)
        print(str(playbook_file))
        return 0

    if args.command == "role-plan":
        plan_file = generate_role_work_plan(Path(args.root), run_id=args.run_id)
        print(str(plan_file))
        return 0

    if args.command == "role-adapters":
        adapters_file = generate_role_adapters(Path(args.root), run_id=args.run_id)
        print(str(adapters_file))
        return 0

    if args.command == "executor-brief":
        brief_file = generate_executor_brief(Path(args.root), run_id=args.run_id)
        print(str(brief_file))
        return 0

    if args.command == "task-plan":
        task_plan_file = generate_task_plan(Path(args.root), run_id=args.run_id, stage=args.stage)
        print(str(task_plan_file))
        return 0

    if args.command == "task-step":
        report = run_task_executor_step(
            Path(args.root),
            run_id=args.run_id,
            task_id=args.task_id,
            status=args.status,
            artifact_refs=list(args.artifact),
            summary=args.summary,
            stage=args.stage,
            notes=args.notes,
            verify_commands=list(args.verify_command),
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["executed"] else 1

    if args.command == "resume":
        report = resume_run(Path(args.root), run_id=args.run_id)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "review":
        payload = record_stage_review(
            Path(args.root),
            run_id=args.run_id,
            review_type=args.type,
            status=args.status,
            comment=args.comment,
            reviewed_by=args.reviewed_by,
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "validate":
        report = validate_run(Path(args.root), run_id=args.run_id)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["valid"] else 1

    if args.command == "index":
        index_file = generate_run_index(Path(args.root))
        print(str(index_file))
        return 0

    if args.command == "manifest":
        manifest_file = generate_delivery_manifest(
            Path(args.root),
            run_id=args.run_id,
            strict=args.strict,
        )
        print(str(manifest_file))
        if args.strict:
            payload = json.loads(manifest_file.read_text(encoding="utf-8"))
            return 0 if payload.get("readinessStatus") == "ready" else 1
        return 0

    if args.command == "bundle":
        release_file = create_release_bundle(
            Path(args.root),
            run_id=args.run_id,
            strict=not args.draft,
        )
        print(str(release_file))
        return 0

    if args.command == "verify-bundle":
        report = verify_release_bundle(Path(args.root), run_id=args.run_id)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["valid"] else 1

    if args.command == "engine-plan":
        plan_file = generate_workflow_engine_plan(Path(args.root), run_id=args.run_id)
        print(str(plan_file))
        return 0

    if args.command == "engine-step":
        report = run_workflow_engine_step(
            Path(args.root),
            run_id=args.run_id,
            artifact_refs=list(args.artifact),
            summary=args.summary,
            approved_by=args.approved_by,
            artifact_type=args.artifact_type,
            allow_release=args.allow_release,
            step_id=args.step_id,
            expected_plan_digest=args.expected_plan_digest,
            force_plan=args.force_plan,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["executed"] else 1

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
