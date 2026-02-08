"""agents/data/ 패키지 — Data Agent 구현.

논문 검색, 데이터베이스 검색, 로컬 파일 파싱을 담당하는 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .data_scout import DataScoutAgent
from .literature import LiteratureAgent
from .local_data import LocalDataAgent

__all__ = [
    "LiteratureAgent",
    "DataScoutAgent",
    "LocalDataAgent",
]

# AgentRegistry에 Data Agent 등록
AGENT_CLASS_MAP.update({
    "literature": LiteratureAgent,
    "data_scout": DataScoutAgent,
    "local_data": LocalDataAgent,
})
