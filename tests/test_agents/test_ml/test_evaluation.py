"""agents/ml/evaluation.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.evaluation import EvaluationAgent


def _make_agent() -> EvaluationAgent:
    """테스트용 EvaluationAgent."""
    return EvaluationAgent(llm=MagicMock(), config=MagicMock())


class TestEvaluationAgent:
    """EvaluationAgent 테스트."""

    def test_agent_name(self):
        """name='evaluation'."""
        agent = _make_agent()
        assert agent.name == "evaluation"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_evaluate_model(self):
        """모델 평가."""
        agent = _make_agent()
        result = await agent.evaluate_model(
            model_id="model-123", dataset_id="ds-456"
        )
        assert result["model_id"] == "model-123"
        assert "metrics" in result
        assert result["status"] == "completed"

    async def test_run_benchmark(self):
        """벤치마크 실행."""
        agent = _make_agent()
        result = await agent.run_benchmark(
            model_id="model-123", benchmark="matbench"
        )
        assert result["benchmark"] == "matbench"
        assert result["status"] == "completed"

    async def test_evaluate_with_metrics(self):
        """커스텀 메트릭으로 평가."""
        agent = _make_agent()
        result = await agent.evaluate_model(
            model_id="m", dataset_id="d", metrics=["mae", "mape"]
        )
        assert "mae" in result["metrics"]
        assert "mape" in result["metrics"]

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
