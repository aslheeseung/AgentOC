"""Agent 분석기/통합기 데이터 모델.

AgentAnalyzer와 AgentIntegrator가 사용하는 Pydantic 모델을 정의한다.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Agent 메타데이터 모델
# ──────────────────────────────────────────────


class ParameterInfo(BaseModel):
    """메서드 파라미터 정보."""

    name: str
    annotation: str = ""
    has_default: bool = False


class MethodInfo(BaseModel):
    """메서드 정보."""

    name: str
    is_async: bool = False
    parameters: list[ParameterInfo] = Field(default_factory=list)
    return_annotation: str = ""
    docstring: str = ""


class ToolInfo(BaseModel):
    """등록된 도구 정보."""

    name: str
    description: str = ""
    parameters: dict = Field(default_factory=dict)


class ActionInfo(BaseModel):
    """execute()에서 디스패치하는 액션 정보."""

    action_name: str
    handler_method: str = ""


class AgentInfo(BaseModel):
    """AST에서 추출한 에이전트 메타데이터."""

    class_name: str
    module_path: str  # 점 표기 모듈 경로 (예: "matsci_builder.agents.simulation.mlip_runner")
    file_path: str  # 파일 시스템 경로
    name: str = ""  # Agent.name 속성
    description: str = ""  # Agent.description 속성
    category: str = ""  # Agent.category 속성
    tools: list[ToolInfo] = Field(default_factory=list)
    actions: list[ActionInfo] = Field(default_factory=list)
    methods: list[MethodInfo] = Field(default_factory=list)
    base_classes: list[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# 검증 모델
# ──────────────────────────────────────────────

VALID_CATEGORIES: set[str] = {
    "core", "data", "simulation", "ml",
    "analysis", "experiment", "output",
}


class ValidationSeverity(str, Enum):
    """검증 이슈 심각도."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationIssue(BaseModel):
    """검증에서 발견된 이슈."""

    severity: ValidationSeverity
    code: str
    message: str
    line: int = 0


class ValidationResult(BaseModel):
    """에이전트 검증 결과."""

    agent: AgentInfo
    valid: bool = True
    issues: list[ValidationIssue] = Field(default_factory=list)


# ──────────────────────────────────────────────
# 통합 모델
# ──────────────────────────────────────────────


class IntegrationStatus(str, Enum):
    """통합 상태."""

    REGISTERED = "registered"
    SKIPPED = "skipped"
    FAILED = "failed"


class IntegrationEntry(BaseModel):
    """개별 에이전트 통합 결과."""

    agent: AgentInfo
    status: IntegrationStatus
    reason: str = ""


class IntegrationResult(BaseModel):
    """전체 통합 결과."""

    entries: list[IntegrationEntry] = Field(default_factory=list)
    total_scanned: int = 0
    total_valid: int = 0

    @property
    def registered(self) -> list[IntegrationEntry]:
        """등록된 에이전트 목록."""
        return [e for e in self.entries if e.status == IntegrationStatus.REGISTERED]

    @property
    def skipped(self) -> list[IntegrationEntry]:
        """스킵된 에이전트 목록."""
        return [e for e in self.entries if e.status == IntegrationStatus.SKIPPED]

    @property
    def failed(self) -> list[IntegrationEntry]:
        """실패한 에이전트 목록."""
        return [e for e in self.entries if e.status == IntegrationStatus.FAILED]
