"""agents/ml/training.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.training import TrainingAgent


def _make_agent() -> TrainingAgent:
    """테스트용 TrainingAgent."""
    return TrainingAgent(llm=MagicMock(), config=MagicMock())


class TestTrainingAgent:
    """TrainingAgent 테스트."""

    def test_agent_name(self):
        """name='training'."""
        agent = _make_agent()
        assert agent.name == "training"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_train_model(self):
        """모델 학습."""
        agent = _make_agent()
        result = await agent.train_model(
            dataset_id="ds-123", model_type="cgcnn", params={"epochs": 50}
        )
        assert "model_id" in result
        assert result["model_type"] == "cgcnn"
        assert result["epochs"] == 50
        assert result["status"] == "completed"

    async def test_load_model(self):
        """모델 로드."""
        agent = _make_agent()
        result = await agent.load_model("model-abc")
        assert result["model_id"] == "model-abc"
        assert result["status"] == "loaded"

    async def test_predict(self):
        """예측."""
        agent = _make_agent()
        result = await agent.predict(
            model_id="model-abc", structures=[{}, {}, {}]
        )
        assert result["num_structures"] == 3
        assert len(result["predictions"]) == 3

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
