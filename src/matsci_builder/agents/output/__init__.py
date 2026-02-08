"""agents/output/ 패키지 — Output Agent 구현.

연구 보고서 생성을 담당하는 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .report import ReportWriterAgent

__all__ = [
    "ReportWriterAgent",
]

# AgentRegistry에 Output Agent 등록
AGENT_CLASS_MAP.update({
    "report_writer": ReportWriterAgent,
})
