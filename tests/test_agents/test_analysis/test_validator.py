"""ValidatorAgent 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.analysis.validator import ValidatorAgent


def _make_agent() -> ValidatorAgent:
    return ValidatorAgent(
        llm=MagicMock(),
        config=MagicMock(),
        memory=MagicMock(),
    )


# TV-01
def test_agent_name():
    agent = _make_agent()
    assert agent.name == "validator"


# TV-02
def test_agent_category():
    agent = _make_agent()
    assert agent.category == "analysis"


# TV-03
@pytest.mark.asyncio
async def test_validate_structure_valid():
    agent = _make_agent()
    result = await agent.validate_structure(structure_dict={
        "num_sites": 4,
        "min_distance": 2.0,
        "volume": 100.0,
    })
    assert result["status"] == "completed"
    assert result["valid"] is True
    assert len(result["checks"]) == 3
    assert all(c["passed"] for c in result["checks"])


# TV-04
@pytest.mark.asyncio
async def test_validate_structure_invalid():
    agent = _make_agent()
    result = await agent.validate_structure(structure_dict={
        "num_sites": 0,
        "min_distance": 0.1,
        "volume": -1.0,
    })
    assert result["valid"] is False
    assert any(not c["passed"] for c in result["checks"])
    assert len(result["warnings"]) > 0


# TV-05
@pytest.mark.asyncio
async def test_validate_energy():
    agent = _make_agent()
    # 정상 범위
    result = await agent.validate_energy(energy=-5.0, formula="NaCl")
    assert result["valid"] is True
    assert result["energy"] == -5.0
    assert result["formula"] == "NaCl"

    # 범위 초과
    result = await agent.validate_energy(energy=100.0, formula="NaCl")
    assert result["valid"] is False


# TV-06
@pytest.mark.asyncio
async def test_validate_forces():
    agent = _make_agent()
    # 정상 힘
    forces = [[0.1, 0.2, 0.3], [0.0, 0.0, 0.0]]
    result = await agent.validate_forces(forces=forces, threshold=50.0)
    assert result["valid"] is True
    assert result["num_exceeded"] == 0
    assert result["total_atoms"] == 2

    # 과도한 힘
    forces = [[100.0, 0.0, 0.0]]
    result = await agent.validate_forces(forces=forces, threshold=50.0)
    assert result["valid"] is False
    assert result["num_exceeded"] == 1


# TV-07
@pytest.mark.asyncio
async def test_execute_unknown_action():
    agent = _make_agent()
    result = await agent.execute("unknown_action", {})
    assert "error" in result
