"""agents/simulation/dft_runner.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.simulation.dft_runner import DFTRunnerAgent


def _make_agent() -> DFTRunnerAgent:
    """테스트용 DFTRunnerAgent."""
    return DFTRunnerAgent(llm=MagicMock(), config=MagicMock())


class TestDFTRunnerAgent:
    """DFTRunnerAgent 테스트."""

    def test_agent_name(self):
        """name='dft_runner'."""
        agent = _make_agent()
        assert agent.name == "dft_runner"

    def test_agent_category(self):
        """category='simulation'."""
        agent = _make_agent()
        assert agent.category == "simulation"

    async def test_execute_run_calculation(self):
        """run_calculation action 실행."""
        agent = _make_agent()
        result = await agent.execute(
            "run_calculation",
            {"structure_dict": {}, "code": "vasp"},
        )
        assert result["code"] == "vasp"
        assert result["status"] == "submitted"
        assert "job_id" in result

    async def test_run_calculation_returns_dict(self):
        """run_calculation dict 반환."""
        agent = _make_agent()
        result = await agent.run_calculation(
            {}, code="quantum_espresso", params={"ecutwfc": 60}
        )
        assert result["code"] == "quantum_espresso"
        assert result["params"]["ecutwfc"] == 60

    async def test_check_status(self):
        """상태 확인."""
        agent = _make_agent()
        result = await agent.check_status("test-job-123")
        assert result["job_id"] == "test-job-123"
        assert "status" in result

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
