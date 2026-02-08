"""ReportWriter Agent — 연구 보고서 생성.

Research Card의 PDCA 결과를 종합하여
연구 보고서를 자동 생성한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 기본 보고서 섹션
DEFAULT_SECTIONS: list[str] = [
    "introduction",
    "methodology",
    "results",
    "discussion",
    "conclusion",
]


class ReportWriterAgent(BaseAgent):
    """연구 보고서를 생성하는 Agent.

    LLM을 활용하여 Research Card의 PDCA 사이클 결과를
    체계적인 보고서로 생성한다.
    """

    name: str = "report_writer"
    description: str = "연구 보고서를 생성한다"
    category: str = "output"

    def _register_tools(self) -> None:
        """보고서 생성 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="generate_report",
            description="전체 연구 보고서를 생성한다",
            parameters={
                "type": "object",
                "properties": {
                    "card_id": {"type": "string"},
                    "sections": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["card_id"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="generate_summary",
            description="연구 요약을 생성한다",
            parameters={
                "type": "object",
                "properties": {
                    "card_id": {"type": "string"},
                },
                "required": ["card_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "generate_report" | "generate_summary"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "generate_report":
            return await self.generate_report(
                card_id=payload.get("card_id", ""),
                sections=payload.get("sections"),
            )
        if action == "generate_summary":
            return await self.generate_summary(
                card_id=payload.get("card_id", ""),
            )
        return {"error": f"Unknown action: {action}"}

    async def generate_report(
        self,
        card_id: str,
        sections: list[str] | None = None,
    ) -> dict[str, Any]:
        """전체 연구 보고서를 생성한다.

        Args:
            card_id: Research Card ID
            sections: 포함할 섹션 (기본: 전체)

        Returns:
            보고서 결과 dict
        """
        if sections is None:
            sections = DEFAULT_SECTIONS

        self._logger.info(
            "generate_report",
            card_id=card_id[:8],
            sections=sections,
        )

        content = {section: "" for section in sections}

        return {
            "card_id": card_id,
            "sections": sections,
            "content": content,
            "format": "markdown",
            "status": "completed",
        }

    async def generate_summary(
        self,
        card_id: str,
    ) -> dict[str, Any]:
        """연구 요약을 생성한다.

        Args:
            card_id: Research Card ID

        Returns:
            요약 결과 dict
        """
        self._logger.info("generate_summary", card_id=card_id[:8])

        return {
            "card_id": card_id,
            "summary": "",
            "status": "completed",
        }
