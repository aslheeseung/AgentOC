"""agents/core/pm_agent.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.core.pm_agent import Intent, ResearchPMAgent
from matsci_builder.config.schema import MatSciConfig, PDCAConfig
from matsci_builder.memory.research_card import ResearchCard


def _make_pm() -> ResearchPMAgent:
    """테스트용 ResearchPMAgent."""
    llm = MagicMock()
    config = MatSciConfig(project_name="test")
    return ResearchPMAgent(llm=llm, config=config)


class TestResearchPMAgent:
    """ResearchPMAgent 테스트."""

    def test_agent_name(self):
        """name='pm'."""
        agent = _make_pm()
        assert agent.name == "pm"

    def test_has_pdca_engine(self):
        """PDCACycleEngine 보유."""
        agent = _make_pm()
        assert agent.pdca_engine is not None

    def test_has_hypothesis_manager(self):
        """HypothesisManager 보유."""
        agent = _make_pm()
        assert agent.hypothesis_mgr is not None

    def test_has_decision_engine(self):
        """DecisionEngine 보유."""
        agent = _make_pm()
        assert agent.decision_engine is not None

    async def test_interpret_new_research(self):
        """새 연구 Intent."""
        agent = _make_pm()
        intent = await agent.interpret("Si 열전도율을 계산해줘")
        assert intent.type == "new_research"
        assert intent.question == "Si 열전도율을 계산해줘"

    async def test_interpret_command(self):
        """/status 명령 Intent."""
        agent = _make_pm()
        intent = await agent.interpret("/status")
        assert intent.type == "command"
        assert intent.command == "/status"

    async def test_interpret_continue(self):
        """기존 카드 있을 때 continue_research."""
        agent = _make_pm()
        card = ResearchCard(id="c1", title="test", main_question="q")
        agent.active_cards["c1"] = card
        intent = await agent.interpret("다음 단계로")
        assert intent.type == "continue_research"
        assert intent.card_id == "c1"

    async def test_handle_new_question(self):
        """Research Card 생성."""
        agent = _make_pm()
        result = await agent.handle_new_question("BaTiO3 강유전 전이 연구")
        assert "card_id" in result
        assert result["phase"] == "plan"
        assert result["sub_phase"] == "P1"
        assert len(agent.active_cards) == 1

    async def test_advance_phase(self):
        """서브페이즈 전진."""
        agent = _make_pm()
        result = await agent.handle_new_question("Test question")
        card_id = result["card_id"]

        advance_result = await agent.advance_phase(card_id)
        assert advance_result["previous"] == "P1"
        assert advance_result["current"] == "P2"

    def test_restore_cards(self):
        """Card 복원."""
        agent = _make_pm()
        cards = [
            ResearchCard(id="c1", title="Card 1", main_question="Q1"),
            ResearchCard(id="c2", title="Card 2", main_question="Q2"),
        ]
        agent.restore_cards(cards)
        assert len(agent.active_cards) == 2
        assert "c1" in agent.active_cards

    def test_get_active_cards(self):
        """활성 Card 목록."""
        agent = _make_pm()
        agent.active_cards["c1"] = ResearchCard(id="c1", title="T", main_question="Q")
        cards = agent.get_active_cards()
        assert len(cards) == 1
