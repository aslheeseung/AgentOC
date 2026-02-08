"""agents/ml/ 패키지 — ML Agent 구현.

데이터셋 구축, 모델 학습, 평가, HPO, Active Learning, 생성 모델을 담당하는 Agent.
"""

from matsci_builder.core.registry import AGENT_CLASS_MAP

from .active_learn import ActiveLearningAgent
from .dataset import DatasetBuilderAgent
from .evaluation import EvaluationAgent
from .generative import GenerativeAgent
from .hpo import HPOAgent
from .training import TrainingAgent

__all__ = [
    "DatasetBuilderAgent",
    "TrainingAgent",
    "EvaluationAgent",
    "HPOAgent",
    "ActiveLearningAgent",
    "GenerativeAgent",
]

# AgentRegistry에 ML Agent 등록
AGENT_CLASS_MAP.update({
    "dataset_builder": DatasetBuilderAgent,
    "training": TrainingAgent,
    "evaluation": EvaluationAgent,
    "hpo": HPOAgent,
    "active_learning": ActiveLearningAgent,
    "generative": GenerativeAgent,
})
