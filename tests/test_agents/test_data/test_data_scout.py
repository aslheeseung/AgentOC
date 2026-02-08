"""agents/data/data_scout.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.data.data_scout import DataScoutAgent


def _make_agent() -> DataScoutAgent:
    """테스트용 DataScoutAgent."""
    return DataScoutAgent(llm=MagicMock(), config=MagicMock())


class TestDataScoutAgent:
    """DataScoutAgent 테스트."""

    def test_agent_name(self):
        """name='data_scout'."""
        agent = _make_agent()
        assert agent.name == "data_scout"

    def test_agent_category(self):
        """category='data'."""
        agent = _make_agent()
        assert agent.category == "data"

    async def test_execute_search_materials(self):
        """search_materials action 실행."""
        agent = _make_agent()
        result = await agent.execute(
            "search_materials",
            {"query": "Si", "database": "materials_project"},
        )
        assert "materials" in result
        assert "total" in result

    async def test_search_materials_returns_dict(self):
        """search_materials dict 반환."""
        agent = _make_agent()
        result = await agent.search_materials("Si", database="materials_project")
        assert isinstance(result, dict)
        assert result["database"] == "materials_project"

    async def test_get_structure(self):
        """get_structure 반환."""
        agent = _make_agent()
        result = await agent.get_structure("mp-149", database="materials_project")
        assert result["material_id"] == "mp-149"
        assert result["database"] == "materials_project"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
