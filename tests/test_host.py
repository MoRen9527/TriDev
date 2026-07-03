from __future__ import annotations

import json
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tridev.cli import main
from tridev.host_registry import DEFAULT_HOST_REGISTRY
from tridev.host_runtime import (
    build_host_runtime_probe,
    build_host_usage_profile,
    generate_host_runtime_probe,
    generate_host_usage_profile,
)
from tridev.workflow import ReferenceEvidence, SCHEMA_VERSION, create_run


def _reference_evidence() -> ReferenceEvidence:
    return ReferenceEvidence(
        upstream="https://github.com/shangyankeji/super-dev",
        referencePath="TriMetaverse/reference/super-dev",
        vendorPath="TriDev/vendor/super-dev",
        license="MIT",
        commit="d06e640153bd83fc63ef716e1149cf2b2bbf02ed",
        capabilityMapping=["host"],
        exclusions=["multi-host parity"],
    )


def _write_copilot_surfaces(root: Path) -> None:
    (root / "AGENTS.md").write_text("# TriDev Agent Rules\n", encoding="utf-8")
    instructions = root / ".github" / "copilot-instructions.md"
    instructions.parent.mkdir(parents=True, exist_ok=True)
    instructions.write_text("# TriDev Copilot Rules\n", encoding="utf-8")
    skill = root / ".github" / "skills" / "tridev-core" / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text("---\nname: tridev-core\n---\n", encoding="utf-8")
    agent = root / ".github" / "agents" / "tridev.agent.md"
    agent.parent.mkdir(parents=True, exist_ok=True)
    agent.write_text("---\nname: tridev\n---\n", encoding="utf-8")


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


class TriDevHostTests(unittest.TestCase):
    def test_host_registry_lists_copilot_hosts(self) -> None:
        self.assertEqual(DEFAULT_HOST_REGISTRY.list_host_ids(), ("copilot-cli", "copilot-chat"))

    def test_usage_profile_writes_markdown_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_copilot_surfaces(root)
            create_run(root, run_id="host-run", task="host profile", reference_evidence=_reference_evidence())

            profile = build_host_usage_profile(root, host_id="copilot-cli")
            markdown_file = generate_host_usage_profile(root, host_id="copilot-cli")
            json_file = root / "docs" / "host-onboard" / "copilot-cli-usage-profile.json"

            self.assertEqual(profile["schemaVersion"], SCHEMA_VERSION)
            self.assertEqual(profile["hostId"], "copilot-cli")
            self.assertEqual(profile["latestRun"]["runId"], "host-run")
            self.assertTrue(markdown_file.exists())
            self.assertTrue(json_file.exists())
            payload = json.loads(json_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["primaryTrigger"], "tridev: <需求描述>")
            self.assertIn("python -m tridev.cli knowledge-bundle --root . --run-id <run-id>", payload["recommendedCommands"])
            self.assertIn("`TriDev-copilot-host-assets/docs/runs/*/knowledge-bundle.json`", payload["runtimeArtifacts"])

    def test_runtime_probe_fails_when_copilot_surface_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            probe = build_host_runtime_probe(root, host_id="copilot-cli")

            self.assertEqual(probe["status"], "failed")
            self.assertTrue(any("copilot-instructions" in item for item in probe["blockers"]))

    def test_runtime_probe_passes_with_surface_and_active_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_copilot_surfaces(root)
            create_run(root, run_id="probe-run", task="host probe", reference_evidence=_reference_evidence())

            probe = build_host_runtime_probe(root, host_id="copilot-cli")
            markdown_file = generate_host_runtime_probe(root, host_id="copilot-cli")
            json_file = root / "docs" / "host-onboard" / "copilot-cli-runtime-probe.json"

            self.assertEqual(probe["status"], "passed")
            self.assertEqual(probe["installStatus"], "passed")
            self.assertEqual(probe["surfaceStatus"], "passed")
            self.assertEqual(probe["runtimeStatus"], "passed")
            self.assertGreaterEqual(probe["parityScore"], 100)
            self.assertEqual(probe["latestRun"]["runId"], "probe-run")
            self.assertTrue(markdown_file.exists())
            self.assertTrue(json_file.exists())

    def test_cli_host_profile_and_probe_commands_write_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_copilot_surfaces(root)
            create_run(root, run_id="cli-host-run", task="cli host probe", reference_evidence=_reference_evidence())

            profile_exit = main(["host-profile", "--root", str(root), "--host", "copilot-cli"])
            probe_exit = main(["host-probe", "--root", str(root), "--host", "copilot-cli"])

            self.assertEqual(profile_exit, 0)
            self.assertEqual(probe_exit, 0)
            self.assertTrue((root / "docs" / "host-onboard" / "copilot-cli-usage-profile.md").exists())
            self.assertTrue((root / "docs" / "host-onboard" / "copilot-cli-runtime-probe.md").exists())

    def test_cli_next_and_continue_commands_prepare_latest_run_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            create_run(root, run_id="continue-cli-run", task="cli continue", reference_evidence=_reference_evidence())

            next_stdout = io.StringIO()
            with redirect_stdout(next_stdout):
                next_exit = main(["next", "--root", str(root)])

            continue_stdout = io.StringIO()
            with redirect_stdout(continue_stdout):
                continue_exit = main(["continue", "--root", str(root), "--run-id", "continue-cli-run"])

            next_payload = json.loads(next_stdout.getvalue())
            continue_payload = json.loads(continue_stdout.getvalue())

            self.assertEqual(next_exit, 0)
            self.assertEqual(continue_exit, 0)
            self.assertEqual(next_payload["runId"], "continue-cli-run")
            self.assertEqual(next_payload["resolvedBy"], "latest-active-run")
            self.assertEqual(continue_payload["runId"], "continue-cli-run")
            self.assertEqual(continue_payload["resolvedBy"], "explicit-run-id")
            self.assertTrue(Path(next_payload["preparedFiles"]["knowledgeBundlePath"]).exists())
            self.assertTrue(Path(continue_payload["preparedFiles"]["taskPlanPath"]).exists())

    def test_host_reports_honor_configured_support_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "TriDev"
            support_root = Path(temp_dir) / "TriMetaverse" / "TriDev-copilot-host-assets"
            root.mkdir(parents=True, exist_ok=True)
            _write_copilot_surfaces(root)
            _write_support_config(root, support_root)
            create_run(root, run_id="support-host-run", task="support host", reference_evidence=_reference_evidence())

            markdown_file = generate_host_usage_profile(root, host_id="copilot-cli")
            json_file = support_root / "docs" / "host-onboard" / "copilot-cli-usage-profile.json"
            probe_file = generate_host_runtime_probe(root, host_id="copilot-cli")

            self.assertTrue(markdown_file.exists())
            self.assertTrue(probe_file.exists())
            self.assertTrue(json_file.exists())
            payload = json.loads(json_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["supportRoot"], str(support_root))


if __name__ == "__main__":
    unittest.main()
