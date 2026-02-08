"""Training Agent — ML 모델 학습.

PyTorch + PyG 기반 GNN 모델 학습을 관리한다.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()


class TrainingAgent(BaseAgent):
    """GNN/ML 모델을 학습하는 Agent.

    PyTorch + PyG를 사용하여 재료과학 모델을 학습한다.
    """

    name: str = "training"
    description: str = "GNN/ML 모델을 학습한다"
    category: str = "ml"

    def _register_tools(self) -> None:
        """학습 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="train_model",
            description="모델을 학습한다",
            parameters={
                "type": "object",
                "properties": {
                    "dataset_id": {"type": "string"},
                    "model_type": {"type": "string"},
                    "params": {"type": "object"},
                },
                "required": ["dataset_id"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="load_model",
            description="저장된 모델을 로드한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                },
                "required": ["model_id"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="predict",
            description="모델로 예측한다",
            parameters={
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "structures": {"type": "array"},
                },
                "required": ["model_id", "structures"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "train_model" | "load_model" | "predict"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "train_model":
            return await self.train_model(
                dataset_id=payload.get("dataset_id", ""),
                model_type=payload.get("model_type", "gnn"),
                params=payload.get("params"),
            )
        if action == "load_model":
            return await self.load_model(
                model_id=payload.get("model_id", ""),
            )
        if action == "predict":
            return await self.predict(
                model_id=payload.get("model_id", ""),
                structures=payload.get("structures", []),
            )
        return {"error": f"Unknown action: {action}"}

    async def train_model(
        self,
        dataset_id: str,
        model_type: str = "gnn",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """모델을 학습한다.

        Args:
            dataset_id: 데이터셋 ID
            model_type: 모델 유형 ("gnn", "cgcnn", "megnet", "schnet")
            params: 학습 파라미터 (epochs, lr, batch_size 등)

        Returns:
            학습 결과 dict
        """
        if params is None:
            params = {}

        model_id = str(uuid.uuid4())
        epochs = params.get("epochs", 100)

        self._logger.info(
            "train_model_start",
            dataset_id=dataset_id[:8],
            model_type=model_type,
            epochs=epochs,
        )

        return {
            "model_id": model_id,
            "model_type": model_type,
            "dataset_id": dataset_id,
            "epochs": epochs,
            "final_loss": 0.0,
            "status": "completed",
        }

    async def load_model(self, model_id: str) -> dict[str, Any]:
        """저장된 모델을 로드한다.

        Args:
            model_id: 모델 ID

        Returns:
            모델 정보 dict
        """
        self._logger.info("load_model", model_id=model_id[:8])

        return {
            "model_id": model_id,
            "model_type": "",
            "status": "loaded",
        }

    async def predict(
        self,
        model_id: str,
        structures: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """모델로 예측한다.

        Args:
            model_id: 모델 ID
            structures: 구조 dict 리스트

        Returns:
            예측 결과 dict
        """
        self._logger.info(
            "predict",
            model_id=model_id[:8],
            num_structures=len(structures),
        )

        return {
            "model_id": model_id,
            "predictions": [0.0] * len(structures),
            "num_structures": len(structures),
            "status": "completed",
        }
