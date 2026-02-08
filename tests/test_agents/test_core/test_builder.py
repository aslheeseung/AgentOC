"""agents/core/builder.py 테스트."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from matsci_builder.agents.core.builder import BuilderAgent


def _make_builder() -> BuilderAgent:
    """테스트용 BuilderAgent."""
    llm = MagicMock()
    config = MagicMock()
    return BuilderAgent(llm=llm, config=config)


class TestBuilderAgent:
    """BuilderAgent 테스트."""

    def test_agent_name(self):
        """name='builder'."""
        agent = _make_builder()
        assert agent.name == "builder"

    def test_agent_category(self):
        """category='core'."""
        agent = _make_builder()
        assert agent.category == "core"

    async def test_execute_build_agent(self):
        """build_agent action 실행."""
        agent = _make_builder()
        result = await agent.execute(
            "build_agent",
            {"name": "custom_agent", "description": "Custom task handler"},
        )
        assert result["created"] is True
        assert result["name"] == "custom_agent"

    async def test_build_agent_creates(self):
        """Agent 생성."""
        agent = _make_builder()
        result = await agent.build_agent("test_agent", "Test description")
        assert result["created"] is True
        assert result["agent"].name == "test_agent"

    async def test_build_agent_returns_dict(self):
        """결과 dict."""
        agent = _make_builder()
        result = await agent.build_agent("a", "b")
        assert isinstance(result, dict)
        assert "name" in result
        assert "description" in result
        assert "created" in result
