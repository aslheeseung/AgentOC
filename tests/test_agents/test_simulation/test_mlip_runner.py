"""agents/simulation/mlip_runner.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.simulation.mlip_runner import MLIPRunnerAgent


def _make_agent() -> MLIPRunnerAgent:
    """테스트용 MLIPRunnerAgent."""
    return MLIPRunnerAgent(llm=MagicMock(), config=MagicMock())


class TestMLIPRunnerAgent:
    """MLIPRunnerAgent 테스트."""

    def test_agent_name(self):
        """name='mlip_runner'."""
        agent = _make_agent()
        assert agent.name == "mlip_runner"

    def test_agent_category(self):
        """category='simulation'."""
        agent = _make_agent()
        assert agent.category == "simulation"

    async def test_execute_run_md(self):
        """run_md action 실행."""
        agent = _make_agent()
        result = await agent.execute(
            "run_md",
            {"structure_dict": {}, "model": "mace", "steps": 100},
        )
        assert result["status"] == "completed"
        assert result["model"] == "mace"

    async def test_run_md_returns_dict(self):
        """run_md dict 반환."""
        agent = _make_agent()
        result = await agent.run_md({}, model="chgnet", steps=500)
        assert result["steps"] == 500
        assert result["model"] == "chgnet"
        assert "trajectory_length" in result

    async def test_single_point(self):
        """단일점 에너지 계산."""
        agent = _make_agent()
        result = await agent.single_point({}, model="mace")
        assert result["model"] == "mace"
        assert "energy" in result
        assert result["status"] == "completed"

    async def test_optimize(self):
        """구조 최적화."""
        agent = _make_agent()
        result = await agent.optimize({}, model="mace", fmax=0.01)
        assert result["fmax"] == 0.01
        assert "converged" in result
        assert result["status"] == "completed"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
