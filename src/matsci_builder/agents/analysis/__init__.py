"""agents/analysis/ 패키지 — Analysis Agent 구현.

물성 분석, 물리적 타당성 검증을 담당하는 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .property import PropertyAnalyzerAgent
from .validator import ValidatorAgent

__all__ = [
    "PropertyAnalyzerAgent",
    "ValidatorAgent",
]

# AgentRegistry에 Analysis Agent 등록
AGENT_CLASS_MAP.update({
    "property_analyzer": PropertyAnalyzerAgent,
    "validator": ValidatorAgent,
})
