from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class HostDefinition:
    hostId: str
    displayName: str
    protocolMode: str
    protocolSummary: str
    maturityTier: str
    supportsSlash: bool
    primaryTrigger: str
    fallbackTriggers: tuple[str, ...]
    officialSurfaces: tuple[str, ...]
    runtimeArtifacts: tuple[str, ...]
    resumePrompt: str


@dataclass(frozen=True, slots=True)
class HostRegistry:
    definitions: tuple[HostDefinition, ...]
    _by_id: dict[str, HostDefinition] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        by_id: dict[str, HostDefinition] = {}
        duplicates: list[str] = []
        for definition in self.definitions:
            if definition.hostId in by_id:
                duplicates.append(definition.hostId)
            by_id[definition.hostId] = definition
        if duplicates:
            raise ValueError(f"Duplicate host ids in registry: {', '.join(sorted(set(duplicates)))}")
        object.__setattr__(self, "_by_id", by_id)

    def require(self, host_id: str) -> HostDefinition:
        definition = self._by_id.get(str(host_id).strip())
        if definition is None:
            raise KeyError(host_id)
        return definition

    def list_host_ids(self) -> tuple[str, ...]:
        return tuple(definition.hostId for definition in self.definitions)


DEFAULT_HOST_REGISTRY = HostRegistry(
    definitions=(
        HostDefinition(
            hostId="copilot-cli",
            displayName="GitHub Copilot CLI",
            protocolMode="rules-first",
            protocolSummary="AGENTS.md + .github/copilot-instructions.md + skill text trigger",
            maturityTier="copilot-first",
            supportsSlash=False,
            primaryTrigger="tridev: <需求描述>",
            fallbackTriggers=("tridev：<需求描述>", "tridev: 继续当前流程"),
            officialSurfaces=(
                "Project root `AGENTS.md`",
                "Project-level `.github/copilot-instructions.md`",
                "Project-level `.github/skills/tridev-core/SKILL.md`",
                "Project-level `.github/agents/tridev.agent.md`",
            ),
            runtimeArtifacts=(
                "`TriDev-copilot-host-assets/docs/runs/*/workflow-state.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/SESSION_BRIEF.md`",
                "`TriDev-copilot-host-assets/docs/runs/*/knowledge-bundle.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/host-prompt-context.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/coding-task-plan.json`",
            ),
            resumePrompt="tridev: 继续当前流程",
        ),
        HostDefinition(
            hostId="copilot-chat",
            displayName="GitHub Copilot Chat",
            protocolMode="rules-first",
            protocolSummary="AGENTS.md + .github/copilot-instructions.md + skill text trigger",
            maturityTier="copilot-first",
            supportsSlash=False,
            primaryTrigger="tridev: <需求描述>",
            fallbackTriggers=("tridev：<需求描述>", "tridev: 现在下一步是什么"),
            officialSurfaces=(
                "Project root `AGENTS.md`",
                "Project-level `.github/copilot-instructions.md`",
                "Project-level `.github/skills/tridev-core/SKILL.md`",
                "Project-level `.github/agents/tridev.agent.md`",
            ),
            runtimeArtifacts=(
                "`TriDev-copilot-host-assets/docs/runs/*/workflow-state.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/SESSION_BRIEF.md`",
                "`TriDev-copilot-host-assets/docs/runs/*/knowledge-bundle.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/host-prompt-context.json`",
                "`TriDev-copilot-host-assets/docs/runs/*/coding-task-plan.json`",
            ),
            resumePrompt="tridev: 现在下一步是什么",
        ),
    )
)
