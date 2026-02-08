"""agents/simulation/structure.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.simulation.structure import StructureBuilderAgent


def _make_agent() -> StructureBuilderAgent:
    """테스트용 StructureBuilderAgent."""
    return StructureBuilderAgent(llm=MagicMock(), config=MagicMock())


class TestStructureBuilderAgent:
    """StructureBuilderAgent 테스트."""

    def test_agent_name(self):
        """name='structure_builder'."""
        agent = _make_agent()
        assert agent.name == "structure_builder"

    def test_agent_category(self):
        """category='simulation'."""
        agent = _make_agent()
        assert agent.category == "simulation"

    async def test_build_supercell(self):
        """초셀 생성."""
        agent = _make_agent()
        result = await agent.build_supercell(
            {"num_sites": 2}, scaling_matrix=[2, 2, 2]
        )
        assert result["original_sites"] == 2
        assert result["supercell_sites"] == 16  # 2 * 2*2*2
        assert result["status"] == "completed"

    async def test_create_defect(self):
        """결함 생성."""
        agent = _make_agent()
        result = await agent.create_defect(
            {"num_sites": 8}, defect_type="vacancy", site_index=0
        )
        assert result["defect_type"] == "vacancy"
        assert result["new_sites"] == 7  # vacancy removes 1
        assert result["status"] == "completed"

    async def test_create_slab(self):
        """슬랩 생성."""
        agent = _make_agent()
        result = await agent.create_slab(
            {}, miller_index=[1, 1, 0], min_thickness=15.0
        )
        assert result["miller_index"] == [1, 1, 0]
        assert result["min_thickness"] == 15.0
        assert result["status"] == "completed"

    async def test_apply_doping(self):
        """도핑 적용."""
        agent = _make_agent()
        result = await agent.apply_doping({}, dopant="Al", site_index=0)
        assert result["dopant"] == "Al"
        assert result["new_species"] == "Al"
        assert result["status"] == "completed"

    async def test_execute_unknown_action(self):
        """알 수 없는 action → error."""
        agent = _make_agent()
        result = await agent.execute("unknown", {})
        assert "error" in result
