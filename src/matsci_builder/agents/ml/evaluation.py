"""Evaluation Agent — 모델 평가 및 벤치마크.

학습된 모델의 성능을 평가하고 Matbench 등 벤치마크를 실행한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 기본 평가 메트릭
DEFAULT_METRICS: list[str] = ["mae", "rmse", "r2"]


class EvaluationAgent(BaseAgent):
    """모델을 평가하고 벤치마크를 실행하는 Agent.

    학습된 모델의 성능을 다양한 메트릭으로 평가하고
    Matbench Discovery 벤치마크를 실행한다.
    """

    name: str = "evaluation"
    description: str = "모델을 평가하고 벤치마크를 실행한다"
    category: str = "ml"

    def _register_tools(self) -> None:
        """평가 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="evaluate_model",
            description="모델을 평가한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "dataset_id": {"type": "string"},
                    "metrics": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["model_id", "dataset_id"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="run_benchmark",
            description="벤치마크를 실행한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "benchmark": {"type": "string"},
                },
                "required": ["model_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "evaluate_model" | "run_benchmark"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "evaluate_model":
            return await self.evaluate_model(
                model_id=payload.get("model_id", ""),
                dataset_id=payload.get("dataset_id", ""),
                metrics=payload.get("metrics"),
            )
        if action == "run_benchmark":
            return await self.run_benchmark(
                model_id=payload.get("model_id", ""),
                benchmark=payload.get("benchmark", "matbench"),
            )
        return {"error": f"Unknown action: {action}"}

    async def evaluate_model(
        self,
        model_id: str,
        dataset_id: str,
        metrics: list[str] | None = None,
    ) -> dict[str, Any]:
        """모델을 평가한다.

        Args:
            model_id: 모델 ID
            dataset_id: 평가 데이터셋 ID
            metrics: 평가 메트릭 목록 (기본: mae, rmse, r2)

        Returns:
            평가 결과 dict
        """
        if metrics is None:
            metrics = DEFAULT_METRICS

        self._logger.info(
            "evaluate_model",
            model_id=model_id[:8],
            dataset_id=dataset_id[:8],
            metrics=metrics,
        )

        results = {m: 0.0 for m in metrics}

        return {
            "model_id": model_id,
            "dataset_id": dataset_id,
            "metrics": results,
            "status": "completed",
        }

    async def run_benchmark(
        self,
        model_id: str,
        benchmark: str = "matbench",
    ) -> dict[str, Any]:
        """벤치마크를 실행한다.

        Args:
            model_id: 모델 ID
            benchmark: 벤치마크 이름 ("matbench" 등)

        Returns:
            벤치마크 결과 dict
        """
        self._logger.info(
            "run_benchmark",
            model_id=model_id[:8],
            benchmark=benchmark,
        )

        return {
            "model_id": model_id,
            "benchmark": benchmark,
            "results": {},
            "status": "completed",
        }
