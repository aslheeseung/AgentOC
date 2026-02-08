"""agents/core/ 패키지 — Core Agent 구현.

항상 활성화되는 4개 핵심 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .builder import BuilderAgent
from .planner import PlannerAgent
from .pm_agent import ResearchPMAgent
from .router import RouterAgent

__all__ = [
    "PlannerAgent",
    "RouterAgent",
    "BuilderAgent",
    "ResearchPMAgent",
]

# AgentRegistry에 Core Agent 등록
AGENT_CLASS_MAP.update({
    "planner": PlannerAgent,
    "router": RouterAgent,
    "builder": BuilderAgent,
    "pm": ResearchPMAgent,
})
