"""PropertyAnalyzerAgent 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.analysis.property import PropertyAnalyzerAgent


def _make_agent() -> PropertyAnalyzerAgent:
    return PropertyAnalyzerAgent(
        llm=MagicMock(),
        config=MagicMock(),
        memory=MagicMock(),
    )


# TP-01
def test_agent_name():
    agent = _make_agent()
    assert agent.name == "property_analyzer"


# TP-02
def test_agent_category():
    agent = _make_agent()
    assert agent.category == "analysis"


# TP-03
@pytest.mark.asyncio
async def test_analyze_rdf():
    agent = _make_agent()
    trajectory = [{"coords": [[0, 0, 0]]}, {"coords": [[1, 1, 1]]}]
    result = await agent.analyze_rdf(trajectory=trajectory, r_max=8.0, n_bins=50)
    assert result["status"] == "completed"
    assert result["r_max"] == 8.0
    assert result["n_bins"] == 50
    assert result["frames_analyzed"] == 2
    assert "rdf_data" in result


# TP-04
@pytest.mark.asyncio
async def test_analyze_msd():
    agent = _make_agent()
    trajectory = [{"coords": [[0, 0, 0]]}] * 5
    result = await agent.analyze_msd(trajectory=trajectory)
    assert result["status"] == "completed"
    assert result["timesteps"] == 5
    assert "msd_data" in result
    assert "diffusion_coefficient" in result


# TP-05
@pytest.mark.asyncio
async def test_compute_property():
    agent = _make_agent()
    result = await agent.compute_property(
        structure_dict={"formula": "NaCl"},
        property_name="density",
    )
    assert result["status"] == "completed"
    assert result["property_name"] == "density"
    assert "value" in result
    assert "unit" in result


# TP-06
@pytest.mark.asyncio
async def test_execute_unknown_action():
    agent = _make_agent()
    result = await agent.execute("unknown_action", {})
    assert "error" in result
