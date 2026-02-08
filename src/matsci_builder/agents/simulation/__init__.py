"""agents/simulation/ 패키지 — Simulation Agent 구현.

MLIP MD, 구조 생성, DFT 계산을 담당하는 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .dft_runner import DFTRunnerAgent
from .mlip_runner import MLIPRunnerAgent
from .structure import StructureBuilderAgent

__all__ = [
    "MLIPRunnerAgent",
    "StructureBuilderAgent",
    "DFTRunnerAgent",
]

# AgentRegistry에 Simulation Agent 등록
AGENT_CLASS_MAP.update({
    "mlip_runner": MLIPRunnerAgent,
    "structure_builder": StructureBuilderAgent,
    "dft_runner": DFTRunnerAgent,
})
