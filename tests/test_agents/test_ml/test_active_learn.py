"""agents/ml/active_learn.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.active_learn import ActiveLearningAgent


def _make_agent() -> ActiveLearningAgent:
    """테스트용 ActiveLearningAgent."""
    return ActiveLearningAgent(llm=MagicMock(), config=MagicMock())


class TestActiveLearningAgent:
    """ActiveLearningAgent 테스트."""

    def test_agent_name(self):
        """name='active_learning'."""
        agent = _make_agent()
        assert agent.name == "active_learning"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_run_al_cycle(self):
        """AL 사이클 실행."""
        agent = _make_agent()
        pool = [{}, {}, {}, {}, {}]
        result = await agent.run_al_cycle(
            model_id="m-123", pool=pool, n_select=3
        )
        assert result["n_select"] == 3
        assert len(result["selected_indices"]) == 3
        assert result["status"] == "completed"

    async def test_select_candidates(self):
        """후보 선택."""
        agent = _make_agent()
        pool = [{}, {}, {}]
        result = await agent.select_candidates(
            model_id="m-123", pool=pool, n_select=2, strategy="diversity"
        )
        assert result["strategy"] == "diversity"
        assert result["n_select"] == 2
        assert len(result["scores"]) == 2

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
