"""project_scaffold_validation — pytest validation suite for project_scaffold CLI.

Run: python -m pytest tests/project_scaffold_validation.py -v
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Ensure TriDev src is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tridev.project_scaffold import (
    SIX_LAYER_FILES,
    EXTRA_ROOT_FILES,
    ScaffoldResult,
    scaffold_project,
)


# ── ADE output contract tests ─────────────────────────────────────────────

class TestADEOutputContract:
    """Verify scaffold_result.to_ade_json() is ADE-compliant."""

    def test_empty_result_ade_format(self):
        result = ScaffoldResult(
            project_name="test",
            project_root=Path("/tmp/test"),
            project_type="module",
            check_time="2026-08-01T00:00:00Z",
        )
        ade = result.to_ade_json()

        assert "status" in ade
        assert ade["status"] in ("pass", "fail", "partial")
        assert "summary" in ade
        assert "total" in ade["summary"]
        assert "passed" in ade["summary"]
        assert "errors" in ade["summary"]
        assert "changes" in ade
        assert isinstance(ade["changes"], list)
        assert "errors" in ade
        assert isinstance(ade["errors"], list)
        assert "check_time" in ade

    def test_pass_when_all_created(self):
        result = ScaffoldResult(
            project_name="test",
            project_root=Path("/tmp/test"),
            project_type="module",
            files_created=["a.md", "b.md"],
            check_time="2026-08-01T00:00:00Z",
        )
        ade = result.to_ade_json()
        assert ade["status"] == "pass"
        assert ade["summary"]["passed"] == 2
        assert ade["summary"]["errors"] == 0

    def test_fail_when_only_errors(self):
        result = ScaffoldResult(
            project_name="test",
            project_root=Path("/tmp/test"),
            project_type="module",
            errors=[{"item": "x", "reason": "fail"}],
            check_time="2026-08-01T00:00:00Z",
        )
        ade = result.to_ade_json()
        assert ade["status"] == "fail"

    def test_partial_when_errors_with_successes(self):
        result = ScaffoldResult(
            project_name="test",
            project_root=Path("/tmp/test"),
            project_type="module",
            files_created=["a.md"],
            errors=[{"item": "x", "reason": "fail"}],
            check_time="2026-08-01T00:00:00Z",
        )
        ade = result.to_ade_json()
        assert ade["status"] == "partial"


# ── Baseline completeness tests ───────────────────────────────────────────

class TestBaselineCompleteness:
    """Verify the 14-file baseline is correctly defined."""

    def test_six_layer_has_14_files(self):
        """project-repo-document-baseline.md defines exactly 14 core files."""
        assert len(SIX_LAYER_FILES) == 14, (
            f"Expected 14 six-layer baseline files, got {len(SIX_LAYER_FILES)}"
        )

    def test_product_layer_has_4_files(self):
        product_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/product/")]
        assert len(product_files) == 4
        assert "docs/product/PROJECT.md" in SIX_LAYER_FILES
        assert "docs/product/REQUIREMENTS.md" in SIX_LAYER_FILES
        assert "docs/product/ROADMAP.md" in SIX_LAYER_FILES
        assert "docs/product/STATE.md" in SIX_LAYER_FILES

    def test_engineering_layer_has_3_files(self):
        eng_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/engineering/")]
        assert len(eng_files) == 3
        assert "docs/engineering/DESIGN.md" in SIX_LAYER_FILES
        assert "docs/engineering/ROADMAP.md" in SIX_LAYER_FILES
        assert "docs/engineering/STATE.md" in SIX_LAYER_FILES

    def test_execution_layer_has_1_file(self):
        exec_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/execution/")]
        assert len(exec_files) == 1
        assert "docs/execution/README.md" in SIX_LAYER_FILES

    def test_registry_layer_has_4_files(self):
        registry_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/registry/")]
        assert len(registry_files) == 4
        assert "docs/registry/README.md" in SIX_LAYER_FILES
        assert "docs/registry/business-state.md" in SIX_LAYER_FILES
        assert "docs/registry/product-state.md" in SIX_LAYER_FILES
        assert "docs/registry/code-state.md" in SIX_LAYER_FILES

    def test_workflow_layer_has_1_file(self):
        wf_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/workflow/")]
        assert len(wf_files) == 1
        assert "docs/workflow/README.md" in SIX_LAYER_FILES

    def test_training_layer_has_1_file(self):
        train_files = [f for f in SIX_LAYER_FILES if f.startswith("docs/training/")]
        assert len(train_files) == 1
        assert "docs/training/README.md" in SIX_LAYER_FILES

    def test_extra_root_files_have_4(self):
        """Extra root files: .gitignore, AGENTS.md, README.md, project.md."""
        assert len(EXTRA_ROOT_FILES) == 4
        assert ".gitignore" in EXTRA_ROOT_FILES
        assert "AGENTS.md" in EXTRA_ROOT_FILES
        assert "README.md" in EXTRA_ROOT_FILES
        assert "project.md" in EXTRA_ROOT_FILES

    def test_all_templates_support_format(self):
        """All template strings support .format() with project_name and project_type."""
        all_templates = dict(SIX_LAYER_FILES)
        all_templates.update(EXTRA_ROOT_FILES)
        for path, template in all_templates.items():
            try:
                rendered = template.format(
                    project_name="TestProject",
                    project_type="module",
                    created_at="2026-08-01T00:00:00Z",
                )
                assert len(rendered) > 0, f"Template {path} rendered empty"
            except KeyError as e:
                pytest.fail(f"Template {path} has unrecognized format key: {e}")


# ── Scaffold execution tests ──────────────────────────────────────────────

class TestScaffoldDryRun:
    def test_dry_run_does_not_write_files(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="DryRunTest",
            sync=False,
        )
        # All files should be marked as [dry-run] prefixed
        assert len(result.files_created) > 0
        for f in result.files_created:
            assert f.startswith("[dry-run]")
        # No files should actually exist on disk
        project_dir = tmp_path / "DryRunTest"
        assert not project_dir.exists()
        assert result.git_initialized is False
        assert result.git_committed is False

    def test_dry_run_has_codegraph_hint(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="Test",
            sync=False,
        )
        assert "CodeGraph" in result.codegraph_hint


class TestScaffoldSync:
    def test_sync_writes_all_files(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="SyncTest",
            sync=True,
            skip_git=True,
        )
        assert len(result.files_created) > 0
        assert len(result.errors) == 0

        project_dir = tmp_path / "SyncTest"
        assert project_dir.is_dir()

        # Check all 18 files (14 baseline + 4 extras)
        for rel_path in list(SIX_LAYER_FILES) + list(EXTRA_ROOT_FILES):
            target = project_dir / rel_path
            assert target.is_file(), f"Missing: {rel_path}"

    def test_sync_creates_valid_readme(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="MyModule",
            sync=True,
            skip_git=True,
        )
        readme = tmp_path / "MyModule" / "README.md"
        content = readme.read_text(encoding="utf-8")
        assert "MyModule" in content
        assert "快速开始" in content or "Quick" in content

    def test_sync_project_md_has_correct_type(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="TestService",
            project_type="service",
            sync=True,
            skip_git=True,
        )
        project_md = tmp_path / "TestService" / "project.md"
        content = project_md.read_text(encoding="utf-8")
        assert "TestService" in content
        assert "service" in content

    def test_sync_skips_git_when_requested(self, tmp_path: Path):
        result = scaffold_project(
            target_root=tmp_path,
            project_name="NoGitTest",
            sync=True,
            skip_git=True,
        )
        assert result.git_initialized is False
        assert result.git_committed is False

    def test_second_run_skips_existing_files(self, tmp_path: Path):
        # First run
        scaffold_project(
            target_root=tmp_path,
            project_name="SkipTest",
            sync=True,
            skip_git=True,
        )
        # Second run — should skip all
        result = scaffold_project(
            target_root=tmp_path,
            project_name="SkipTest",
            sync=True,
            skip_git=True,
        )
        assert len(result.files_created) == 0
        assert len(result.files_skipped) > 0
