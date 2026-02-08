"""core/integrator.py 테스트."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from matsci_builder.config.schema import AgentsConfig, MatSciConfig
from matsci_builder.core.analyzer_models import (
    AgentInfo,
    IntegrationStatus,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
)
from matsci_builder.core.integrator import AgentIntegrator
from matsci_builder.core.registry import AGENT_CLASS_MAP


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────


@pytest.fixture
def integrator() -> AgentIntegrator:
    return AgentIntegrator()


@pytest.fixture
def config() -> MatSciConfig:
    return MatSciConfig(project_name="test-project")


@pytest.fixture
def valid_agent_info() -> AgentInfo:
    return AgentInfo(
        class_name="MLIPRunnerAgent",
        module_path="matsci_builder.agents.simulation.mlip_runner",
        file_path="src/matsci_builder/agents/simulation/mlip_runner.py",
        name="test_mlip_runner",
        description="MLIP runner for testing",
        category="simulation",
    )


@pytest.fixture
def valid_result(valid_agent_info: AgentInfo) -> ValidationResult:
    return ValidationResult(agent=valid_agent_info, valid=True, issues=[])


@pytest.fixture
def invalid_agent_info() -> AgentInfo:
    return AgentInfo(
        class_name="BadAgent",
        module_path="nonexistent.module",
        file_path="nowhere.py",
        name="",
        description="",
        category="core",
    )


@pytest.fixture
def invalid_result(invalid_agent_info: AgentInfo) -> ValidationResult:
    return ValidationResult(
        agent=invalid_agent_info,
        valid=False,
        issues=[ValidationIssue(
            severity=ValidationSeverity.ERROR,
            code="MISSING_NAME",
            message="name 속성이 없습니다",
        )],
    )


@pytest.fixture(autouse=True)
def _clean_agent_map():
    """테스트 후 AGENT_CLASS_MAP을 원상복구한다."""
    original = dict(AGENT_CLASS_MAP)
    yield
    AGENT_CLASS_MAP.clear()
    AGENT_CLASS_MAP.update(original)


# ──────────────────────────────────────────────
# integrate 테스트
# ──────────────────────────────────────────────


class TestIntegrate:
    """integrate() 테스트."""

    def test_single_agent(
        self,
        integrator: AgentIntegrator,
        valid_agent_info: AgentInfo,
        valid_result: ValidationResult,
    ) -> None:
        """단일 에이전트 통합."""
        result = integrator.integrate(
            [valid_agent_info], [valid_result],
        )
        assert len(result.registered) == 1
        assert result.registered[0].agent.name == "test_mlip_runner"
        assert "test_mlip_runner" in AGENT_CLASS_MAP

    def test_config_update(
        self,
        integrator: AgentIntegrator,
        valid_agent_info: AgentInfo,
        valid_result: ValidationResult,
        config: MatSciConfig,
    ) -> None:
        """config.agents 업데이트."""
        result = integrator.integrate(
            [valid_agent_info], [valid_result], config=config,
        )
        assert len(result.registered) == 1
        assert "test_mlip_runner" in config.agents.simulation

    def test_skip_invalid(
        self,
        integrator: AgentIntegrator,
        invalid_agent_info: AgentInfo,
        invalid_result: ValidationResult,
    ) -> None:
        """무효 에이전트 스킵."""
        result = integrator.integrate(
            [invalid_agent_info], [invalid_result], skip_invalid=True,
        )
        assert len(result.skipped) == 1
        assert len(result.registered) == 0

    def test_name_collision(
        self,
        integrator: AgentIntegrator,
        valid_agent_info: AgentInfo,
        valid_result: ValidationResult,
    ) -> None:
        """이름 충돌 시 스킵."""
        # 먼저 등록
        AGENT_CLASS_MAP["test_mlip_runner"] = object  # type: ignore[assignment]
        result = integrator.integrate(
            [valid_agent_info], [valid_result],
        )
        assert len(result.skipped) == 1
        assert "이미 등록됨" in result.skipped[0].reason

    def test_import_failure(
        self, integrator: AgentIntegrator,
    ) -> None:
        """import 실패."""
        info = AgentInfo(
            class_name="GhostAgent",
            module_path="nonexistent.module.ghost",
            file_path="ghost.py",
            name="ghost",
            description="Ghost",
            category="core",
        )
        vr = ValidationResult(agent=info, valid=True)
        result = integrator.integrate([info], [vr])
        assert len(result.failed) == 1


# ──────────────────────────────────────────────
# generate_report 테스트
# ──────────────────────────────────────────────


class TestGenerateReport:
    """generate_report() 테스트."""

    def test_report(
        self,
        integrator: AgentIntegrator,
        valid_agent_info: AgentInfo,
        valid_result: ValidationResult,
    ) -> None:
        """보고서 생성."""
        result = integrator.integrate(
            [valid_agent_info], [valid_result],
        )
        report = integrator.generate_report(result)
        assert "# Agent Integration Report" in report
        assert "Registered" in report
        assert "test_mlip_runner" in report


# ──────────────────────────────────────────────
# generate_init_snippet 테스트
# ──────────────────────────────────────────────


class TestGenerateInitSnippet:
    """generate_init_snippet() 테스트."""

    def test_snippet(
        self,
        integrator: AgentIntegrator,
        valid_agent_info: AgentInfo,
    ) -> None:
        """코드 스니펫 생성."""
        snippet = integrator.generate_init_snippet([valid_agent_info])
        assert "from matsci_builder.agents.simulation.mlip_runner import MLIPRunnerAgent" in snippet
        assert '"test_mlip_runner": MLIPRunnerAgent' in snippet
        assert "AGENT_CLASS_MAP.update" in snippet

    def test_empty_snippet(self, integrator: AgentIntegrator) -> None:
        """빈 리스트."""
        snippet = integrator.generate_init_snippet([])
        assert snippet == ""
