"""agents/core/router.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.core.router import RouterAgent


def _make_router() -> RouterAgent:
    """테스트용 RouterAgent."""
    llm = MagicMock()
    config = MagicMock()
    return RouterAgent(llm=llm, config=config)


_AGENTS = [
    {"name": "mlip_runner", "description": "MLIP MD", "tools": []},
    {"name": "structure_builder", "description": "Structure", "tools": []},
    {"name": "training", "description": "Training", "tools": []},
]


class TestRouterAgent:
    """RouterAgent 테스트."""

    def test_agent_name(self):
        """name='router'."""
        agent = _make_router()
        assert agent.name == "router"

    def test_agent_category(self):
        """category='core'."""
        agent = _make_router()
        assert agent.category == "core"

    async def test_execute_route_task(self):
        """route_task action 실행."""
        agent = _make_router()
        result = await agent.execute(
            "route_task",
            {"task": "Run MLIP MD simulation", "available_agents": _AGENTS},
        )
        assert "agent" in result
        assert result["agent"] == "mlip_runner"

    async def test_find_best_agent_keyword(self):
        """키워드 매칭."""
        agent = _make_router()
        result = agent._find_best_agent("Run molecular dynamics with MACE", _AGENTS)
        assert result == "mlip_runner"

    async def test_find_best_agent_not_found(self):
        """매칭 실패."""
        agent = _make_router()
        result = agent._find_best_agent("Do something unknown", _AGENTS)
        assert result is None

    async def test_route_task_returns_dict(self):
        """결과 dict."""
        agent = _make_router()
        result = await agent.route_task("Build supercell structure", _AGENTS)
        assert isinstance(result, dict)
        assert "agent" in result
        assert "task" in result
        assert "confidence" in result
