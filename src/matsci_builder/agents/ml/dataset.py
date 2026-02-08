"""DatasetBuilder Agent — 데이터셋 구축.

구조/물성 데이터를 수집하여 ML 학습용 데이터셋을 생성한다.
Feature 엔지니어링과 train/val/test 분할을 지원한다.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()


class DatasetBuilderAgent(BaseAgent):
    """데이터셋을 구축하고 feature 엔지니어링을 수행하는 Agent.

    다양한 데이터 소스에서 구조/물성을 수집하고
    ML 학습에 필요한 feature를 생성한다.
    """

    name: str = "dataset_builder"
    description: str = "데이터셋을 구축하고 feature 엔지니어링을 수행한다"
    category: str = "ml"

    def _register_tools(self) -> None:
        """데이터셋 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="build_dataset",
            description="데이터셋을 구축한다",
            parameters={
                "type": "object",
                "properties": {
                    "sources": {"type": "array", "items": {"type": "string"}},
                    "target_property": {"type": "string"},
                },
                "required": ["sources", "target_property"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="add_features",
            description="Feature 엔지니어링을 수행한다",
            parameters={
                "type": "object",
                "properties": {
                    "dataset_id": {"type": "string"},
                    "feature_types": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["dataset_id", "feature_types"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="split_data",
            description="데이터를 train/val/test로 분할한다",
            parameters={
                "type": "object",
                "properties": {
                    "dataset_id": {"type": "string"},
                    "ratios": {"type": "array", "items": {"type": "number"}},
                },
                "required": ["dataset_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "build_dataset" | "add_features" | "split_data"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "build_dataset":
            return await self.build_dataset(
                sources=payload.get("sources", []),
                target_property=payload.get("target_property", ""),
            )
        if action == "add_features":
            return await self.add_features(
                dataset_id=payload.get("dataset_id", ""),
                feature_types=payload.get("feature_types", []),
            )
        if action == "split_data":
            return await self.split_data(
                dataset_id=payload.get("dataset_id", ""),
                ratios=payload.get("ratios"),
            )
        return {"error": f"Unknown action: {action}"}

    async def build_dataset(
        self,
        sources: list[str],
        target_property: str,
    ) -> dict[str, Any]:
        """데이터셋을 구축한다.

        Args:
            sources: 데이터 소스 목록 (파일 경로 또는 DB 이름)
            target_property: 예측할 물성명

        Returns:
            데이터셋 정보 dict
        """
        dataset_id = str(uuid.uuid4())
        self._logger.info(
            "build_dataset",
            sources=sources,
            target_property=target_property,
        )

        return {
            "dataset_id": dataset_id,
            "sources": sources,
            "target_property": target_property,
            "num_samples": 0,
            "status": "created",
        }

    async def add_features(
        self,
        dataset_id: str,
        feature_types: list[str],
    ) -> dict[str, Any]:
        """Feature 엔지니어링을 수행한다.

        Args:
            dataset_id: 데이터셋 ID
            feature_types: 생성할 feature 유형 (예: "composition", "structure", "soap")

        Returns:
            feature 정보 dict
        """
        self._logger.info(
            "add_features",
            dataset_id=dataset_id[:8],
            feature_types=feature_types,
        )

        return {
            "dataset_id": dataset_id,
            "feature_types": feature_types,
            "num_features": len(feature_types) * 10,
            "status": "completed",
        }

    async def split_data(
        self,
        dataset_id: str,
        ratios: list[float] | None = None,
    ) -> dict[str, Any]:
        """데이터를 분할한다.

        Args:
            dataset_id: 데이터셋 ID
            ratios: 분할 비율 [train, val, test] (기본: [0.8, 0.1, 0.1])

        Returns:
            분할 정보 dict
        """
        if ratios is None:
            ratios = [0.8, 0.1, 0.1]

        self._logger.info(
            "split_data",
            dataset_id=dataset_id[:8],
            ratios=ratios,
        )

        return {
            "dataset_id": dataset_id,
            "splits": {
                "train": ratios[0],
                "val": ratios[1] if len(ratios) > 1 else 0.1,
                "test": ratios[2] if len(ratios) > 2 else 0.1,
            },
            "status": "completed",
        }
