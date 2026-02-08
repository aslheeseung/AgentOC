"""agents/data/literature.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.data.literature import LiteratureAgent


def _make_agent() -> LiteratureAgent:
    """테스트용 LiteratureAgent."""
    return LiteratureAgent(llm=MagicMock(), config=MagicMock())


class TestLiteratureAgent:
    """LiteratureAgent 테스트."""

    def test_agent_name(self):
        """name='literature'."""
        agent = _make_agent()
        assert agent.name == "literature"

    def test_agent_category(self):
        """category='data'."""
        agent = _make_agent()
        assert agent.category == "data"

    async def test_execute_search_papers(self):
        """search_papers action 실행."""
        agent = _make_agent()
        result = await agent.execute(
            "search_papers",
            {"query": "MACE potential", "sources": []},
        )
        assert "papers" in result
        assert "total" in result

    async def test_search_papers_returns_dict(self):
        """search_papers 빈 소스로도 dict 반환."""
        agent = _make_agent()
        result = await agent.search_papers("test query", sources=[])
        assert isinstance(result, dict)
        assert result["query"] == "test query"
        assert result["papers"] == []

    async def test_get_paper_details(self):
        """get_paper_details 반환."""
        agent = _make_agent()
        result = await agent.get_paper_details("arxiv:1234", source="arxiv")
        assert result["id"] == "arxiv:1234"
        assert result["source"] == "arxiv"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
