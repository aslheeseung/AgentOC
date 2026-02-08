"""에이전트 자동 통합기.

AgentAnalyzer가 추출한 정보를 바탕으로 에이전트를
AGENT_CLASS_MAP에 자동 등록하고 config를 업데이트한다.
"""

from __future__ import annotations

import importlib
from typing import Any

import structlog

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.analyzer_models import (
    AgentInfo,
    IntegrationEntry,
    IntegrationResult,
    IntegrationStatus,
    ValidationResult,
    ValidationSeverity,
)
from matsci_builder.core.registry import AGENT_CLASS_MAP

logger = structlog.get_logger()


class IntegratorError(Exception):
    """통합기 에러."""


class AgentIntegrator:
    """에이전트 자동 통합기.

    분석/검증된 에이전트를 AGENT_CLASS_MAP에 등록하고
    MatSciConfig의 agents 섹션을 업데이트한다.
    """

    def __init__(self) -> None:
        self._logger = logger.bind(component="agent_integrator")

    def integrate(
        self,
        agents: list[AgentInfo],
        validation_results: list[ValidationResult],
        config: MatSciConfig | None = None,
        skip_invalid: bool = True,
    ) -> IntegrationResult:
        """에이전트를 레지스트리와 config에 통합한다.

        Args:
            agents: 통합할 AgentInfo 리스트
            validation_results: 검증 결과 리스트
            config: 업데이트할 MatSciConfig (None이면 config 미변경)
            skip_invalid: True면 유효하지 않은 에이전트 스킵

        Returns:
            IntegrationResult
        """
        # 검증 결과를 class_name으로 매핑
        valid_map: dict[str, ValidationResult] = {
            vr.agent.class_name: vr for vr in validation_results
        }

        result = IntegrationResult(
            total_scanned=len(agents),
            total_valid=sum(1 for vr in validation_results if vr.valid),
        )

        for info in agents:
            vr = valid_map.get(info.class_name)

            # 검증 결과가 없는 경우
            if vr is None:
                result.entries.append(IntegrationEntry(
                    agent=info,
                    status=IntegrationStatus.SKIPPED,
                    reason="검증 결과 없음",
                ))
                continue

            # 유효하지 않은 에이전트
            if not vr.valid:
                if skip_invalid:
                    errors = [
                        i.message for i in vr.issues
                        if i.severity == ValidationSeverity.ERROR
                    ]
                    result.entries.append(IntegrationEntry(
                        agent=info,
                        status=IntegrationStatus.SKIPPED,
                        reason=f"검증 실패: {'; '.join(errors)}",
                    ))
                    continue

            # 이미 등록된 이름 충돌
            if info.name in AGENT_CLASS_MAP:
                result.entries.append(IntegrationEntry(
                    agent=info,
                    status=IntegrationStatus.SKIPPED,
                    reason=f"이름 '{info.name}'이(가) 이미 등록됨",
                ))
                continue

            # 동적 import + 등록
            try:
                cls = self._import_agent_class(info)
                AGENT_CLASS_MAP[info.name] = cls
                self._logger.info(
                    "agent_registered",
                    name=info.name,
                    class_name=info.class_name,
                    module=info.module_path,
                )

                # config 업데이트
                if config is not None:
                    self._update_config(config, info)

                result.entries.append(IntegrationEntry(
                    agent=info,
                    status=IntegrationStatus.REGISTERED,
                ))
            except Exception as e:
                self._logger.warning(
                    "agent_import_failed",
                    name=info.name,
                    error=str(e),
                )
                result.entries.append(IntegrationEntry(
                    agent=info,
                    status=IntegrationStatus.FAILED,
                    reason=str(e),
                ))

        return result

    def generate_report(self, result: IntegrationResult) -> str:
        """통합 결과 Markdown 보고서를 생성한다.

        Args:
            result: IntegrationResult

        Returns:
            Markdown 문자열
        """
        lines: list[str] = [
            "# Agent Integration Report",
            "",
            f"- Scanned: {result.total_scanned}",
            f"- Valid: {result.total_valid}",
            f"- Registered: {len(result.registered)}",
            f"- Skipped: {len(result.skipped)}",
            f"- Failed: {len(result.failed)}",
            "",
        ]

        if result.registered:
            lines.append("## Registered")
            lines.append("")
            lines.append("| Name | Class | Module |")
            lines.append("|------|-------|--------|")
            for entry in result.registered:
                lines.append(
                    f"| {entry.agent.name} | {entry.agent.class_name} "
                    f"| {entry.agent.module_path} |"
                )
            lines.append("")

        if result.skipped:
            lines.append("## Skipped")
            lines.append("")
            lines.append("| Name | Class | Reason |")
            lines.append("|------|-------|--------|")
            for entry in result.skipped:
                name = entry.agent.name or "(no name)"
                lines.append(
                    f"| {name} | {entry.agent.class_name} | {entry.reason} |"
                )
            lines.append("")

        if result.failed:
            lines.append("## Failed")
            lines.append("")
            lines.append("| Name | Class | Error |")
            lines.append("|------|-------|-------|")
            for entry in result.failed:
                lines.append(
                    f"| {entry.agent.name} | {entry.agent.class_name} "
                    f"| {entry.reason} |"
                )
            lines.append("")

        return "\n".join(lines)

    def generate_init_snippet(self, agents: list[AgentInfo]) -> str:
        """__init__.py에 삽입할 import/등록 코드를 생성한다.

        Args:
            agents: AgentInfo 리스트

        Returns:
            Python 코드 문자열
        """
        if not agents:
            return ""

        lines: list[str] = [
            "from matsci_builder.core.registry import AGENT_CLASS_MAP",
            "",
        ]

        # import 문 생성
        for info in agents:
            lines.append(
                f"from {info.module_path} import {info.class_name}"
            )

        lines.append("")

        # AGENT_CLASS_MAP 업데이트
        lines.append("AGENT_CLASS_MAP.update({")
        for info in agents:
            lines.append(f'    "{info.name}": {info.class_name},')
        lines.append("})")
        lines.append("")

        return "\n".join(lines)

    # ──────────────────────────────────────────
    # Internal
    # ──────────────────────────────────────────

    def _import_agent_class(self, info: AgentInfo) -> type:
        """모듈을 동적으로 import하고 클래스를 반환한다."""
        module = importlib.import_module(info.module_path)
        cls = getattr(module, info.class_name, None)
        if cls is None:
            raise IntegratorError(
                f"모듈 '{info.module_path}'에서 "
                f"클래스 '{info.class_name}'을(를) 찾을 수 없습니다"
            )
        return cls

    def _update_config(self, config: MatSciConfig, info: AgentInfo) -> None:
        """config.agents 섹션에 에이전트를 추가한다."""
        category_list = getattr(config.agents, info.category, None)
        if category_list is None:
            self._logger.debug(
                "config_category_not_found",
                category=info.category,
            )
            return
        if info.name not in category_list:
            category_list.append(info.name)
            self._logger.debug(
                "config_updated",
                category=info.category,
                name=info.name,
            )
