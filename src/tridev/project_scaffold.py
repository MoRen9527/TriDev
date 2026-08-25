"""project_scaffold — ADE 项目创建 CLI.

根据 project-repo-document-baseline.md 六层文档基线自动生成 14 文件 +
.gitignore + AGENTS.md + README.md + project.md，执行 git init 和初始 commit，
并提示 CodeGraph 初始化。

用法:
  python -m tridev.project_scaffold init --project-name X --type module --sync --format json
"""

from __future__ import annotations

import argparse
import hashlib
import json as _json
import os
import subprocess
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# 六层文档基线：14 文件
# ---------------------------------------------------------------------------

SIX_LAYER_FILES: dict[str, str] = {
    # Product layer
    "docs/product/PROJECT.md": (
        "# {project_name}\n\n"
        "> 待初始化。本文件用于定义项目名称、定位、目标用户、核心边界。\n\n"
        "## 项目定位\n\n待定义。\n\n"
        "## 目标用户\n\n待定义。\n\n"
        "## 核心业务目标\n\n待定义。\n\n"
        "## 当前范围与边界\n\n待定义。\n\n"
        "## 关联模块与依赖\n\n待定义。\n"
    ),
    "docs/product/REQUIREMENTS.md": (
        "# 需求文档\n\n"
        "> 待初始化。本文件用于定义功能需求、用户场景、业务规则和验收口径。\n\n"
        "## 需求背景\n\n待定义。\n\n"
        "## 用户场景与核心流程\n\n待定义。\n\n"
        "## 功能需求清单\n\n待定义。\n\n"
        "## 业务规则与约束\n\n待定义。\n\n"
        "## 验收口径\n\n待定义。\n"
    ),
    "docs/product/ROADMAP.md": (
        "# 产品路线图\n\n"
        "> 待初始化。本文件用于定义版本节奏、优先级和关键依赖。\n\n"
        "## 版本规划\n\n待定义。\n\n"
        "## Epic / Feature 优先级\n\n待定义。\n\n"
        "## 关键依赖与上线窗口\n\n待定义。\n"
    ),
    "docs/product/STATE.md": (
        "# 产品状态\n\n"
        "> 待初始化。本文件用于跟踪产品当前阶段、范围变更和风险。\n\n"
        "## 当前产品阶段\n\n`待初始化`\n\n"
        "## 已确认范围\n\n待定义。\n\n"
        "## 进行中事项\n\n待定义。\n\n"
        "## 风险与阻塞\n\n待定义。\n"
    ),
    # Engineering layer
    "docs/engineering/DESIGN.md": (
        "# 技术设计\n\n"
        "> 待初始化。本文件用于定义总体架构、关键模块、数据结构和接口。\n\n"
        "## 总体架构\n\n待定义。\n\n"
        "## 关键模块\n\n待定义。\n\n"
        "## 数据结构与接口\n\n待定义。\n\n"
        "## 技术选型与约束\n\n待定义。\n\n"
        "## 关键 trade-off\n\n待定义。\n"
    ),
    "docs/engineering/ROADMAP.md": (
        "# 技术路线图\n\n"
        "> 待初始化。本文件用于定义技术交付波次和基础设施准备。\n\n"
        "## 实施波次\n\n待定义。\n\n"
        "## 技术依赖与前置条件\n\n待定义。\n\n"
        "## 测试、发布与回滚准备\n\n待定义。\n"
    ),
    "docs/engineering/STATE.md": (
        "# 技术状态\n\n"
        "> 待初始化。本文件用于跟踪技术实现进度、风险和质量。\n\n"
        "## 当前实现阶段\n\n`待初始化`\n\n"
        "## 已完成\n\n待定义。\n\n"
        "## 进行中\n\n待定义。\n\n"
        "## 风险与债务\n\n待定义。\n"
    ),
    # Execution layer
    "docs/execution/README.md": (
        "# 执行层文档\n\n"
        "> 待初始化。本目录用于存放各 workstream / phase 的阶段计划、总结和验证记录。\n\n"
        "## 目录约定\n\n"
        "- `docs/execution/<workstream>/<phase>/PLAN.md` — 阶段计划\n"
        "- `docs/execution/<workstream>/<phase>/SUMMARY.md` — 阶段总结\n"
        "- `docs/execution/<workstream>/<phase>/VERIFICATION.md` — 阶段验证\n\n"
        "## 当前 workstream\n\n待定义。\n"
    ),
    # Registry layer
    "docs/registry/README.md": (
        "# Registry 层文档\n\n"
        "> 待初始化。本目录用于存放模块 business / product / code 状态登记与索引。\n\n"
        "## 文档清单\n\n"
        "- `business-state.md` — 模块商业定位、边界和阶段口径\n"
        "- `product-state.md` — 模块产品事实、成熟度和依赖\n"
        "- `code-state.md` — 模块代码结构、实现范围和质量风险\n\n"
        "## 真源优先级\n\n"
        "business-state > product-state > code-state\n"
    ),
    "docs/registry/business-state.md": (
        "# 模块商业状态\n\n"
        "> 待初始化。本文件用于记录模块商业定位、默认职责、边界和阶段口径。\n\n"
        "## 模块定位\n\n`{project_name}` — 待定义。\n\n"
        "## 默认职责\n\n待定义。\n\n"
        "## 边界条件\n\n待定义。\n\n"
        "## 当前阶段口径\n\n`待初始化`\n"
    ),
    "docs/registry/product-state.md": (
        "# 模块产品状态\n\n"
        "> 待初始化。本文件用于记录模块产品事实、成熟度和待确认项。\n\n"
        "## 产品成熟度\n\n`待初始化`\n\n"
        "## 已确认事实\n\n待定义。\n\n"
        "## 待确认项\n\n待定义。\n"
    ),
    "docs/registry/code-state.md": (
        "# 模块代码状态\n\n"
        "> 待初始化。本文件用于记录模块代码结构、实现范围和质量风险。\n\n"
        "## 代码结构概览\n\n待定义。\n\n"
        "## 实现范围\n\n待定义。\n\n"
        "## 质量风险与缺口\n\n待定义。\n"
    ),
    # Workflow layer
    "docs/workflow/README.md": (
        "# Workflow 层文档\n\n"
        "> 待初始化。本目录用于存放模块内部流程、迁移、编排、交接与治理文档。\n\n"
        "## 当前流程入口\n\n待定义。\n\n"
        "## 待补齐\n\n- 模块内部工作流规范\n- 跨模块协作流程\n- 迁移与交接记录\n"
    ),
    # Training layer
    "docs/training/README.md": (
        "# Training 层文档\n\n"
        "> 待初始化。本目录用于存放岗位、模块、代码、流程和使用方式的培训与导读文档。\n\n"
        "## 培训入口\n\n待定义。\n\n"
        "## 待补齐\n\n- 模块 onboarding 指南\n- 代码导读\n- 流程培训材料\n"
    ),
}

# Extra root files (beyond the 14 baseline)
EXTRA_ROOT_FILES: dict[str, str] = {
    ".gitignore": textwrap.dedent("""\
        __pycache__/
        *.pyc
        .pytest_cache/
        node_modules/
        dist/
        build/
        .env
        .env.local
        .codegraph/
        *.egg-info/
        .DS_Store
    """),
    "AGENTS.md": textwrap.dedent("""\
        # {project_name} — Agent 配置

        > 待初始化。本文件定义模块级 agent 入口和配置。

        ## 模块 Agent

        待定义。

        ## Live Entry

        待定义。
    """),
    "README.md": textwrap.dedent("""\
        # {project_name}

        > 待初始化。{project_name} 模块。

        ## 概述

        待定义。

        ## 快速开始

        待定义。

        ## 文档索引

        - [产品文档](docs/product/)
        - [技术文档](docs/engineering/)
        - [执行记录](docs/execution/)
        - [Registry](docs/registry/)
        - [Workflow](docs/workflow/)
        - [Training](docs/training/)
    """),
    "project.md": textwrap.dedent("""\
        # {project_name} — 项目总览

        > 待初始化。本项目由 ADE project_scaffold CLI 自动生成。

        ## 项目信息

        - **名称**: {project_name}
        - **类型**: {project_type}
        - **创建时间**: {created_at}

        ## 目录结构

        ```
        {project_name}/
        ├── docs/
        │   ├── product/       # 产品侧文档
        │   ├── engineering/   # 技术侧文档
        │   ├── execution/     # 执行层文档
        │   ├── registry/      # 状态登记文档
        │   ├── workflow/      # 流程与机制文档
        │   └── training/      # 培训与导读文档
        ├── src/               # 源代码
        ├── tests/             # 测试代码
        ├── .gitignore
        ├── AGENTS.md
        ├── README.md
        └── project.md
        ```
    """),
}


# ---------------------------------------------------------------------------
# ADE data types
# ---------------------------------------------------------------------------

@dataclass
class ScaffoldResult:
    project_name: str
    project_root: Path
    project_type: str
    files_created: list[str] = field(default_factory=list)
    files_skipped: list[str] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    git_initialized: bool = False
    git_committed: bool = False
    codegraph_hint: str = ""
    check_time: str = ""

    def to_ade_json(self) -> dict:
        total = len(self.files_created) + len(self.files_skipped) + len(self.errors)
        passed = len(self.files_created)
        error_count = len(self.errors)

        status = "pass"
        if error_count > 0 and passed == 0:
            status = "fail"
        elif error_count > 0:
            status = "partial"

        return {
            "status": status,
            "check_time": self.check_time,
            "summary": {
                "total": total,
                "passed": passed,
                "skipped": len(self.files_skipped),
                "errors": error_count,
            },
            "changes": [
                {"action": "created", "target": f, "hash": ""}
                for f in self.files_created
            ] + [
                {"action": "skipped", "target": f, "reason": "already_exists"}
                for f in self.files_skipped
            ],
            "errors": self.errors,
            "git": {
                "initialized": self.git_initialized,
                "committed": self.git_committed,
            },
            "codegraph_hint": self.codegraph_hint,
        }


# ---------------------------------------------------------------------------
# core logic
# ---------------------------------------------------------------------------

def scaffold_project(
    target_root: str | Path,
    project_name: str,
    *,
    project_type: str = "module",
    sync: bool = False,
    skip_git: bool = False,
) -> ScaffoldResult:
    """Generate the 14-file six-layer baseline in *target_root*.

    The project is created under ``<target_root>/<project_name>/``.

    Args:
        target_root: Parent directory where the project directory will be created.
        project_name: Name of the project (used as directory name).
        project_type: Type identifier (e.g. "module", "service", "app").
        sync: When True, actually write files. When False, dry-run only.
        skip_git: When True, skip git init and initial commit.
    """
    check_time = datetime.now(timezone.utc).isoformat()
    project_root = Path(target_root).resolve() / project_name

    result = ScaffoldResult(
        project_name=project_name,
        project_root=project_root,
        project_type=project_type,
        check_time=check_time,
    )

    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Generate all six-layer baseline files
    all_files = dict(SIX_LAYER_FILES)
    all_files.update(EXTRA_ROOT_FILES)

    for rel_path, template in all_files.items():
        content = template.format(
            project_name=project_name,
            project_type=project_type,
            created_at=created_at,
        )

        target_path = project_root / rel_path

        if target_path.exists():
            result.files_skipped.append(str(target_path))
            continue

        if sync:
            try:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.write_text(content, encoding="utf-8")
                result.files_created.append(str(target_path))
            except OSError as exc:
                result.errors.append({
                    "item": str(target_path),
                    "reason": f"write_error: {exc}",
                })
        else:
            result.files_created.append(f"[dry-run] {target_path}")

    # Git init + initial commit
    if sync and not skip_git:
        try:
            # git init
            init_result = subprocess.run(
                ["git", "init"],
                cwd=str(project_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            if init_result.returncode == 0:
                result.git_initialized = True
            else:
                result.errors.append({
                    "item": "git init",
                    "reason": f"exit_code={init_result.returncode}: {init_result.stderr[:200]}",
                })

            if result.git_initialized:
                # git add -A
                subprocess.run(
                    ["git", "add", "-A"],
                    cwd=str(project_root),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30,
                )

                # git commit
                commit_result = subprocess.run(
                    ["git", "commit", "-m", f"init: {project_name} scaffold — ADE project_scaffold CLI"
                     f"\n\nGenerated 14-file six-layer baseline + root docs."
                     f"\n\nCo-Authored-By: Claude Fable 5 <noreply@anthropic.com>"],
                    cwd=str(project_root),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30,
                )
                if commit_result.returncode == 0:
                    result.git_committed = True
                else:
                    result.errors.append({
                        "item": "git commit",
                        "reason": f"exit_code={commit_result.returncode}: {commit_result.stderr[:200]}",
                    })
        except FileNotFoundError:
            result.errors.append({"item": "git", "reason": "git_not_found_in_path"})
        except subprocess.TimeoutExpired:
            result.errors.append({"item": "git", "reason": "git_command_timed_out"})

    # CodeGraph hint
    result.codegraph_hint = (
        "CodeGraph not yet initialized for this project. "
        "Run `codegraph init -i` from the project root to build the index."
    )

    return result


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project_scaffold",
        description=textwrap.dedent("""\
            ADE 项目创建 CLI。
            根据 project-repo-document-baseline.md 六层文档基线自动生成
            14 文件 + .gitignore + AGENTS.md + README.md + project.md。
        """),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            示例:
              python -m tridev.project_scaffold init --project-name MyModule --type module --sync --format json
              python -m tridev.project_scaffold init --project-name MyService --type service --format json
              python -m tridev.project_scaffold init --project-name MyModule --type module --sync --skip-git
        """),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize a new project scaffold.")
    init_parser.add_argument(
        "--project-name",
        required=True,
        help="Project name (used as directory name and in document placeholders).",
    )
    init_parser.add_argument(
        "--type",
        dest="project_type",
        default="module",
        choices=["module", "service", "app", "library", "tool"],
        help="Project type identifier (default: module).",
    )
    init_parser.add_argument(
        "--target-root",
        default=".",
        help="Parent directory where the project directory will be created (default: current directory).",
    )
    init_parser.add_argument(
        "--sync",
        action="store_true",
        default=False,
        help="Actually write files to disk. Default is dry-run only.",
    )
    init_parser.add_argument(
        "--skip-git",
        action="store_true",
        default=False,
        help="Skip 'git init' and initial commit even in --sync mode.",
    )
    init_parser.add_argument(
        "--format",
        choices=["json"],
        default="json",
        help="Output format (currently only 'json' is supported).",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command != "init":
        print(_json.dumps({
            "status": "fail",
            "check_time": datetime.now(timezone.utc).isoformat(),
            "summary": {"total": 0, "passed": 0, "errors": 1},
            "errors": [{"item": args.command, "reason": "unknown_command"}],
        }, ensure_ascii=False, indent=2))
        return 1

    target_root = Path(args.target_root).resolve()
    project_name = args.project_name.strip()

    # Validate project name
    if not project_name:
        print(_json.dumps({
            "status": "fail",
            "check_time": datetime.now(timezone.utc).isoformat(),
            "summary": {"total": 0, "passed": 0, "errors": 1},
            "errors": [{"item": "project_name", "reason": "empty_project_name"}],
        }, ensure_ascii=False, indent=2))
        return 1

    # Check for invalid characters in project name
    invalid_chars = set(r'<>:"/\|?*')
    if any(c in project_name for c in invalid_chars):
        print(_json.dumps({
            "status": "fail",
            "check_time": datetime.now(timezone.utc).isoformat(),
            "summary": {"total": 0, "passed": 0, "errors": 1},
            "errors": [{"item": "project_name", "reason": f"contains_invalid_characters: {project_name}"}],
        }, ensure_ascii=False, indent=2))
        return 1

    # Check if project directory already exists
    project_root = target_root / project_name
    if project_root.exists() and args.sync:
        print(_json.dumps({
            "status": "fail",
            "check_time": datetime.now(timezone.utc).isoformat(),
            "summary": {"total": 0, "passed": 0, "errors": 1},
            "errors": [{"item": str(project_root), "reason": "project_directory_already_exists"}],
        }, ensure_ascii=False, indent=2))
        return 1

    if not args.sync:
        print(
            f"[project_scaffold] DRY RUN — would scaffold '{project_name}' at {project_root}",
            file=sys.stderr,
        )

    result = scaffold_project(
        target_root=target_root,
        project_name=project_name,
        project_type=args.project_type,
        sync=args.sync,
        skip_git=args.skip_git,
    )

    output = result.to_ade_json()

    if args.sync:
        print(
            f"[project_scaffold] scaffolded {len(result.files_created)} files, "
            f"git_init={result.git_initialized}, git_commit={result.git_committed}",
            file=sys.stderr,
        )

    print(_json.dumps(output, ensure_ascii=False, indent=2))

    if result.errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
