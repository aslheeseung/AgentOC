"""ReportWriterAgent 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.output.report import ReportWriterAgent


def _make_agent() -> ReportWriterAgent:
    return ReportWriterAgent(
        llm=MagicMock(),
        config=MagicMock(),
        memory=MagicMock(),
    )


# TR-01
def test_agent_name():
    agent = _make_agent()
    assert agent.name == "report_writer"


# TR-02
def test_agent_category():
    agent = _make_agent()
    assert agent.category == "output"


# TR-03
@pytest.mark.asyncio
async def test_generate_report():
    agent = _make_agent()
    result = await agent.generate_report(card_id="card-1234-abcd")
    assert result["status"] == "completed"
    assert result["card_id"] == "card-1234-abcd"
    assert result["format"] == "markdown"
    assert len(result["sections"]) == 5
    assert "introduction" in result["sections"]
    assert "conclusion" in result["sections"]
    assert isinstance(result["content"], dict)


# TR-04
@pytest.mark.asyncio
async def test_generate_summary():
    agent = _make_agent()
    result = await agent.generate_summary(card_id="card-1234-abcd")
    assert result["status"] == "completed"
    assert result["card_id"] == "card-1234-abcd"
    assert "summary" in result


# TR-05
@pytest.mark.asyncio
async def test_execute_unknown_action():
    agent = _make_agent()
    result = await agent.execute("unknown_action", {})
    assert "error" in result
