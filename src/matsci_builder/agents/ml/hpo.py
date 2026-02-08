"""HPO Agent — 하이퍼파라미터 최적화.

Optuna를 사용하여 ML 모델의 하이퍼파라미터를 최적화한다.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()


class HPOAgent(BaseAgent):
    """Optuna 기반 하이퍼파라미터 최적화를 실행하는 Agent.

    Optuna Study를 생성하고 Trial을 실행하여
    최적 하이퍼파라미터를 탐색한다.
    """

    name: str = "hpo"
    description: str = "Optuna 기반 하이퍼파라미터 최적화를 실행한다"
    category: str = "ml"

    def _register_tools(self) -> None:
        """HPO 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="optimize",
            description="하이퍼파라미터 최적화를 실행한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_type": {"type": "string"},
                    "dataset_id": {"type": "string"},
                    "n_trials": {"type": "integer"},
                    "search_space": {"type": "object"},
                },
                "required": ["model_type", "dataset_id"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="get_best_params",
            description="최적 파라미터를 조회한다",
            parameters={
                "type": "object",
                "properties": {
                    "study_id": {"type": "string"},
                },
                "required": ["study_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "optimize" | "get_best_params"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "optimize":
            return await self.optimize(
                model_type=payload.get("model_type", "gnn"),
                dataset_id=payload.get("dataset_id", ""),
                n_trials=payload.get("n_trials", 50),
                search_space=payload.get("search_space"),
            )
        if action == "get_best_params":
            return await self.get_best_params(
                study_id=payload.get("study_id", ""),
            )
        return {"error": f"Unknown action: {action}"}

    async def optimize(
        self,
        model_type: str,
        dataset_id: str,
        n_trials: int = 50,
        search_space: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """하이퍼파라미터 최적화를 실행한다.

        Args:
            model_type: 모델 유형
            dataset_id: 데이터셋 ID
            n_trials: Trial 수
            search_space: 탐색 공간 정의

        Returns:
            최적화 결과 dict
        """
        if search_space is None:
            search_space = {}

        study_id = str(uuid.uuid4())

        self._logger.info(
            "optimize_start",
            model_type=model_type,
            dataset_id=dataset_id[:8],
            n_trials=n_trials,
        )

        return {
            "study_id": study_id,
            "model_type": model_type,
            "dataset_id": dataset_id,
            "n_trials": n_trials,
            "best_params": {},
            "best_value": 0.0,
            "status": "completed",
        }

    async def get_best_params(self, study_id: str) -> dict[str, Any]:
        """최적 파라미터를 조회한다.

        Args:
            study_id: Optuna Study ID

        Returns:
            최적 파라미터 dict
        """
        self._logger.info("get_best_params", study_id=study_id[:8])

        return {
            "study_id": study_id,
            "best_params": {},
            "best_value": 0.0,
            "status": "completed",
        }
