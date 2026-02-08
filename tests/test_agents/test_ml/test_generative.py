"""agents/ml/generative.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.ml.generative import GenerativeAgent


def _make_agent() -> GenerativeAgent:
    """테스트용 GenerativeAgent."""
    return GenerativeAgent(llm=MagicMock(), config=MagicMock())


class TestGenerativeAgent:
    """GenerativeAgent 테스트."""

    def test_agent_name(self):
        """name='generative'."""
        agent = _make_agent()
        assert agent.name == "generative"

    def test_agent_category(self):
        """category='ml'."""
        agent = _make_agent()
        assert agent.category == "ml"

    async def test_generate_structures(self):
        """구조 생성."""
        agent = _make_agent()
        result = await agent.generate_structures(
            target_property="band_gap", n_samples=5
        )
        assert result["target_property"] == "band_gap"
        assert result["n_samples"] == 5
        assert result["status"] == "completed"

    async def test_optimize_property(self):
        """물성 최적화."""
        agent = _make_agent()
        result = await agent.optimize_property(
            structure_dict={"formula": "Si"},
            target_property="band_gap",
            target_value=1.5,
        )
        assert result["target_value"] == 1.5
        assert result["target_property"] == "band_gap"
        assert result["status"] == "completed"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
