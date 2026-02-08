"""agents/ml/dataset.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.dataset import DatasetBuilderAgent


def _make_agent() -> DatasetBuilderAgent:
    """테스트용 DatasetBuilderAgent."""
    return DatasetBuilderAgent(llm=MagicMock(), config=MagicMock())


class TestDatasetBuilderAgent:
    """DatasetBuilderAgent 테스트."""

    def test_agent_name(self):
        """name='dataset_builder'."""
        agent = _make_agent()
        assert agent.name == "dataset_builder"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_build_dataset(self):
        """데이터셋 구축."""
        agent = _make_agent()
        result = await agent.build_dataset(
            sources=["mp", "local"], target_property="band_gap"
        )
        assert "dataset_id" in result
        assert result["target_property"] == "band_gap"
        assert result["status"] == "created"

    async def test_add_features(self):
        """Feature 추가."""
        agent = _make_agent()
        result = await agent.add_features(
            dataset_id="test-id", feature_types=["composition", "structure"]
        )
        assert result["feature_types"] == ["composition", "structure"]
        assert result["num_features"] > 0

    async def test_split_data(self):
        """데이터 분할."""
        agent = _make_agent()
        result = await agent.split_data(
            dataset_id="test-id", ratios=[0.7, 0.15, 0.15]
        )
        assert result["splits"]["train"] == 0.7
        assert result["status"] == "completed"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
