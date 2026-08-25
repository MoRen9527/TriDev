"""Phase-level CLI integration for TriTest and TriDeployment.

Each IPD phase gate that requires automated testing or deployment evidence
delegates to TriTest / TriDeployment via their machine-readable CLI interfaces.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

# ── Phase → CLI command mapping ────────────────────────────────────────────────

PHASE_TEST_MAP: dict[str, str] = {
    "DISCOVERY": "discovery",
    "INTELLIGENCE": "intelligence",
    "DESIGNING": "designing",
    "CODING": "coding",
    "VERIFY-INTEGRATION": "integration",
    "REDTEAM": "security",
    "QA": "qa",
    "DEPLOYMENT": "deployment",
    "ASSURANCE": "assurance",
    "DELIVERY": "delivery",
}

# Stages whose phase-result action triggers TriTest
_TRITEST_GATE_STAGES: set[str] = {"VERIFY-INTEGRATION", "REDTEAM", "QA"}

# Stages whose phase-result action triggers TriDeployment
_TRIDEPLOY_GATE_STAGES: set[str] = {"DEPLOYMENT"}

# Validation-only stages (run tritest validate with spec baseline)
_VALIDATE_STAGES: set[str] = {"QA"}

# Default timeout in seconds for subprocess calls
DEFAULT_CLI_TIMEOUT = 300


# ── CLI argument builders ──────────────────────────────────────────────────────

def build_tritest_args(
    phase: str,
    module_path: str | Path,
    *,
    spec_baseline: str | Path | None = None,
    format_json: bool = True,
) -> list[str]:
    """Build args list for ``tritest`` invocation.

    Args:
        phase: IPD stage name (e.g. ``VERIFY-INTEGRATION``).  Mapped through
            ``PHASE_TEST_MAP`` to the TriTest phase value.
        module_path: Filesystem path to the module under test.
        spec_baseline: Path to the spec baseline file (required for ``validate``).
        format_json: When True, append ``--format json`` for machine-readable output.
    """
    test_phase = PHASE_TEST_MAP.get(phase, phase.lower())
    args: list[str] = ["tritest", "run", str(module_path), "--phase", test_phase]
    if format_json:
        args.append("--format")
        args.append("json")
    # spec_baseline is only used by validate, not run — included for future use
    _ = spec_baseline
    return args


def build_tritest_integration_args(
    module_path: str | Path,
    *,
    format_json: bool = True,
) -> list[str]:
    """``tritest run-integration <path> [--format json]``."""
    args: list[str] = ["tritest", "run-integration", str(module_path)]
    if format_json:
        args.extend(["--format", "json"])
    return args


def build_tritest_unit_args(
    module_path: str | Path,
    *,
    format_json: bool = True,
) -> list[str]:
    """``tritest run-unit <path> [--format json]``."""
    args: list[str] = ["tritest", "run-unit", str(module_path)]
    if format_json:
        args.extend(["--format", "json"])
    return args


def build_tritest_security_args(
    module_path: str | Path,
    *,
    format_json: bool = True,
) -> list[str]:
    """``tritest run-security <path> [--format json]``."""
    args: list[str] = ["tritest", "run-security", str(module_path)]
    if format_json:
        args.extend(["--format", "json"])
    return args


def build_tritest_validate_args(
    module_path: str | Path,
    spec_baseline: str | Path,
    *,
    format_json: bool = True,
) -> list[str]:
    """``tritest validate <path> --spec-baseline <baseline> [--format json]``."""
    args: list[str] = [
        "tritest", "validate",
        str(module_path),
        "--spec-baseline", str(spec_baseline),
    ]
    if format_json:
        args.extend(["--format", "json"])
    return args


def build_trideploy_args(
    module_name: str,
    *,
    target: str = "local",
    format_json: bool = True,
) -> list[str]:
    """``trideploy deploy <name> --target <target> [--format json]``."""
    args: list[str] = ["trideploy", "deploy", str(module_name), "--target", str(target)]
    if format_json:
        args.extend(["--format", "json"])
    return args


# ── CLI runners ────────────────────────────────────────────────────────────────

def run_tritest(
    module_path: str | Path,
    phase: str,
    *,
    spec_baseline: str | Path | None = None,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``tritest run`` and return parsed JSON result.

    Returns a dict with keys ``ok``, ``command``, ``exitCode``, ``stdout``,
    ``data`` (parsed JSON), and ``stderr``.
    """
    args = build_tritest_args(phase, module_path, spec_baseline=spec_baseline)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


def run_tritest_integration(
    module_path: str | Path,
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``tritest run-integration`` and return parsed JSON."""
    args = build_tritest_integration_args(module_path)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


def run_tritest_unit(
    module_path: str | Path,
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``tritest run-unit`` and return parsed JSON."""
    args = build_tritest_unit_args(module_path)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


def run_tritest_security(
    module_path: str | Path,
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``tritest run-security`` and return parsed JSON."""
    args = build_tritest_security_args(module_path)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


def run_tritest_validate(
    module_path: str | Path,
    spec_baseline: str | Path,
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``tritest validate`` and return parsed JSON."""
    args = build_tritest_validate_args(module_path, spec_baseline)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


def run_trideploy(
    module_name: str,
    *,
    target: str = "local",
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run ``trideploy deploy`` and return parsed JSON."""
    args = build_trideploy_args(module_name, target=target)
    return _run_json_command(args, cwd=cwd, timeout=timeout)


# ── Gate orchestration ─────────────────────────────────────────────────────────

def get_commands_for_stage(
    stage: str,
    module_path: str | Path,
    *,
    spec_baseline: str | Path | None = None,
    deploy_target: str = "local",
) -> list[tuple[str, list[str]]]:
    """Return a list of ``(label, args)`` tuples for a given IPD stage.

    Each tuple can be passed to ``_run_phase_verify_command`` for execution.
    """
    module_path_str = str(module_path)
    commands: list[tuple[str, list[str]]] = []

    if stage == "VERIFY-INTEGRATION":
        commands.append(("tritest-run-integration", build_tritest_integration_args(module_path_str)))
        commands.append(("tritest-run-unit", build_tritest_unit_args(module_path_str)))
    elif stage == "REDTEAM":
        commands.append(("tritest-run-security", build_tritest_security_args(module_path_str)))
    elif stage == "QA":
        commands.append(("tritest-run-qa", build_tritest_args(stage, module_path_str)))
        if spec_baseline:
            commands.append(("tritest-validate", build_tritest_validate_args(module_path_str, spec_baseline)))
    elif stage == "DEPLOYMENT":
        module_name = Path(module_path_str).name or module_path_str
        commands.append(("trideploy-deploy", build_trideploy_args(module_name, target=deploy_target)))

    return commands


def run_phase_cli_gate(
    stage: str,
    module_path: str | Path,
    *,
    spec_baseline: str | Path | None = None,
    deploy_target: str = "local",
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Execute all CLI commands for an IPD stage gate.

    Returns a dict with ``stage``, ``ok`` (all passed), and ``results`` — a list of
    per-command result dicts.  Non-zero exit codes set ``ok`` to False.
    """
    commands = get_commands_for_stage(
        stage,
        module_path,
        spec_baseline=spec_baseline,
        deploy_target=deploy_target,
    )
    results: list[dict[str, Any]] = []
    all_ok = True
    for label, args in commands:
        result = _run_json_command(args, cwd=cwd, timeout=timeout)
        result["label"] = label
        results.append(result)
        if not result.get("ok", False):
            all_ok = False
    return {
        "stage": stage,
        "ok": all_ok,
        "results": results,
    }


# ── Internal helpers ───────────────────────────────────────────────────────────

def _run_json_command(
    args: list[str],
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Run a CLI command that emits ``--format json`` to stdout.

    Returns:
        ``ok`` — True when exit code is 0
        ``command`` — the shell command string
        ``args`` — arg list
        ``exitCode`` — process exit code
        ``stdout`` — raw stdout (trimmed to 2000 chars)
        ``stderr`` — raw stderr (trimmed to 2000 chars)
        ``data`` — parsed JSON from stdout, or None on parse failure
    """
    working_dir = Path(cwd).resolve() if cwd else Path.cwd()
    command_str = " ".join(args)
    try:
        completed = subprocess.run(
            args,
            cwd=working_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "command": command_str,
            "args": args,
            "exitCode": -1,
            "stdout": "",
            "stderr": f"Command timed out after {timeout}s",
            "data": None,
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "command": command_str,
            "args": args,
            "exitCode": -2,
            "stdout": "",
            "stderr": f"Executable not found: {args[0]}",
            "data": None,
        }

    data: Any = None
    try:
        data = json.loads(completed.stdout) if completed.stdout.strip() else None
    except json.JSONDecodeError:
        data = None

    return {
        "ok": completed.returncode == 0,
        "command": command_str,
        "args": args,
        "exitCode": completed.returncode,
        "stdout": completed.stdout[:2000],
        "stderr": completed.stderr[:2000],
        "data": data,
    }


def _run_phase_verify_command(
    label: str,
    args: list[str],
    *,
    cwd: str | Path | None = None,
    timeout: int = DEFAULT_CLI_TIMEOUT,
) -> dict[str, Any]:
    """Single-command wrapper compatible with ``_run_task_verify_commands`` semantics."""
    result = _run_json_command(args, cwd=cwd, timeout=timeout)
    result["label"] = label
    return result
