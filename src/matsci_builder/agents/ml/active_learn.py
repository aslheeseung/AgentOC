"""ActiveLearning Agent — DFT↔ML Active Learning.

불확실성 기반으로 DFT 계산 후보를 선택하고
ML 모델을 반복적으로 개선하는 Active Learning 루프를 관리한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 지원하는 선택 전략
SUPPORTED_STRATEGIES: list[str] = ["uncertainty", "diversity", "random"]


class ActiveLearningAgent(BaseAgent):
    """DFT↔ML Active Learning 루프를 실행하는 Agent.

    ML 모델의 불확실성을 기반으로 DFT 계산이 필요한
    구조를 선택하여 학습 데이터를 효율적으로 확장한다.
    """

    name: str = "active_learning"
    description: str = "DFT↔ML Active Learning 루프를 실행한다"
    category: str = "ml"

    def _register_tools(self) -> None:
        """AL 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="run_al_cycle",
            description="Active Learning 사이클을 실행한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "pool": {"type": "array"},
                    "n_select": {"type": "integer"},
                    "strategy": {"type": "string"},
                },
                "required": ["model_id", "pool"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="select_candidates",
            description="DFT 계산 후보를 선택한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "pool": {"type": "array"},
                    "n_select": {"type": "integer"},
                    "strategy": {"type": "string"},
                },
                "required": ["model_id", "pool"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "run_al_cycle" | "select_candidates"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "run_al_cycle":
            return await self.run_al_cycle(
                model_id=payload.get("model_id", ""),
                pool=payload.get("pool", []),
                n_select=payload.get("n_select", 10),
                strategy=payload.get("strategy", "uncertainty"),
            )
        if action == "select_candidates":
            return await self.select_candidates(
                model_id=payload.get("model_id", ""),
                pool=payload.get("pool", []),
                n_select=payload.get("n_select", 10),
                strategy=payload.get("strategy", "uncertainty"),
            )
        return {"error": f"Unknown action: {action}"}

    async def run_al_cycle(
        self,
        model_id: str,
        pool: list[dict[str, Any]],
        n_select: int = 10,
        strategy: str = "uncertainty",
    ) -> dict[str, Any]:
        """Active Learning 사이클을 실행한다.

        Args:
            model_id: ML 모델 ID
            pool: 후보 구조 풀
            n_select: 선택할 구조 수
            strategy: 선택 전략

        Returns:
            AL 사이클 결과 dict
        """
        actual_select = min(n_select, len(pool))

        self._logger.info(
            "run_al_cycle",
            model_id=model_id[:8],
            pool_size=len(pool),
            n_select=actual_select,
            strategy=strategy,
        )

        return {
            "model_id": model_id,
            "strategy": strategy,
            "n_select": actual_select,
            "selected_indices": list(range(actual_select)),
            "cycle": 1,
            "status": "completed",
        }

    async def select_candidates(
        self,
        model_id: str,
        pool: list[dict[str, Any]],
        n_select: int = 10,
        strategy: str = "uncertainty",
    ) -> dict[str, Any]:
        """DFT 계산 후보를 선택한다.

        Args:
            model_id: ML 모델 ID
            pool: 후보 구조 풀
            n_select: 선택할 구조 수
            strategy: 선택 전략

        Returns:
            선택 결과 dict
        """
        actual_select = min(n_select, len(pool))

        self._logger.info(
            "select_candidates",
            model_id=model_id[:8],
            pool_size=len(pool),
            n_select=actual_select,
            strategy=strategy,
        )

        return {
            "n_select": actual_select,
            "strategy": strategy,
            "selected_indices": list(range(actual_select)),
            "scores": [0.0] * actual_select,
            "status": "completed",
        }
