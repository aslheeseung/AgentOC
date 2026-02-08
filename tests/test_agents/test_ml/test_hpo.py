"""agents/ml/hpo.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.hpo import HPOAgent


def _make_agent() -> HPOAgent:
    """테스트용 HPOAgent."""
    return HPOAgent(llm=MagicMock(), config=MagicMock())


class TestHPOAgent:
    """HPOAgent 테스트."""

    def test_agent_name(self):
        """name='hpo'."""
        agent = _make_agent()
        assert agent.name == "hpo"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_optimize(self):
        """HPO 실행."""
        agent = _make_agent()
        result = await agent.optimize(
            model_type="gnn", dataset_id="ds-123", n_trials=30
        )
        assert "study_id" in result
        assert result["n_trials"] == 30
        assert result["status"] == "completed"

    async def test_get_best_params(self):
        """최적 파라미터 조회."""
        agent = _make_agent()
        result = await agent.get_best_params("study-abc")
        assert result["study_id"] == "study-abc"
        assert "best_params" in result

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
