"""pdca/cycle.py 테스트."""

import pytest

from matsci_builder.config.schema import PDCAConfig
from matsci_builder.memory.research_card import Hypothesis, HypothesisStatus, ResearchCard
from matsci_builder.pdca.cycle import (
    MaxIterationsExceeded,
    PDCACycleEngine,
    PDCAPhase,
    PDCASubPhase,
)


def _make_card(**kwargs) -> ResearchCard:
    """테스트용 ResearchCard."""
    defaults = {
        "id": "card-1",
        "title": "Test Card",
        "main_question": "Test?",
        "current_phase": "plan",
        "current_sub_phase": "P1",
        "cycle_number": 1,
    }
    defaults.update(kwargs)
    return ResearchCard(**defaults)


def _make_engine(**kwargs) -> PDCACycleEngine:
    """테스트용 PDCACycleEngine."""
    config = PDCAConfig(**kwargs)
    return PDCACycleEngine(config)


class TestTransitions:
    """전이 테이블 테스트."""

    def test_transitions_complete(self):
        """16개 전이 모두 존재."""
        engine = _make_engine()
        assert len(engine.TRANSITIONS) == 16
        for sub in ["P1", "P2", "P3", "P4", "D1", "D2", "D3", "D4",
                     "C1", "C2", "C3", "C4", "A1", "A2", "A3", "A4"]:
            assert sub in engine.TRANSITIONS

    def test_advance_p1_to_p2(self):
        """P1→P2 전진."""
        engine = _make_engine()
        card = _make_card()
        result = engine.advance(card)
        assert result == "P2"
        assert card.current_sub_phase == "P2"
        assert card.current_phase == "plan"

    def test_advance_p4_to_d1(self):
        """P4→D1 Plan→Do 전환."""
        engine = _make_engine()
        card = _make_card(current_sub_phase="P4", current_phase="plan")
        result = engine.advance(card)
        assert result == "D1"
        assert card.current_phase == "do"

    def test_advance_a4_to_p1(self):
        """A4→P1 새 사이클."""
        engine = _make_engine()
        card = _make_card(current_sub_phase="A4", current_phase="act")
        result = engine.advance(card)
        assert result == "P1"
        assert card.cycle_number == 2

    def test_advance_increments_cycle(self):
        """사이클 번호 증가."""
        engine = _make_engine()
        card = _make_card(current_sub_phase="A4", cycle_number=3)
        engine.advance(card)
        assert card.cycle_number == 4

    def test_advance_max_iterations(self):
        """최대 반복 초과 시 MaxIterationsExceeded."""
        engine = _make_engine(max_iterations=3)
        card = _make_card(current_sub_phase="A4", cycle_number=3)
        with pytest.raises(MaxIterationsExceeded):
            engine.advance(card)


class TestHumanCheckpoints:
    """사람 확인 테스트."""

    def test_needs_human_default(self):
        """기본 human_checkpoints: plan.hypothesize, act.decision."""
        engine = _make_engine()
        assert engine.needs_human("P2") is True   # plan.hypothesize
        assert engine.needs_human("A2") is True   # act.decision

    def test_needs_human_false(self):
        """체크포인트 아닌 단계."""
        engine = _make_engine()
        assert engine.needs_human("P1") is False
        assert engine.needs_human("D2") is False

    def test_can_auto_advance_auto_mode(self):
        """auto_mode=True에서 비-체크포인트는 자동 진행."""
        engine = _make_engine(auto_mode=True)
        assert engine.can_auto_advance("P1") is True
        assert engine.can_auto_advance("P2") is False  # checkpoint

    def test_can_auto_advance_manual_mode(self):
        """auto_mode=False에서는 항상 False."""
        engine = _make_engine(auto_mode=False)
        assert engine.can_auto_advance("P1") is False


class TestTermination:
    """종료 조건 테스트."""

    def test_should_terminate_max(self):
        """최대 반복 초과."""
        engine = _make_engine(max_iterations=5)
        card = _make_card(cycle_number=6)
        assert engine.should_terminate(card) is True

    def test_should_terminate_no_active(self):
        """모든 가설이 resolved."""
        engine = _make_engine()
        card = _make_card()
        card.hypotheses = [
            Hypothesis(id="h1", statement="test", status=HypothesisStatus.CONFIRMED),
        ]
        assert engine.should_terminate(card) is True

    def test_sub_to_phase(self):
        """서브페이즈→페이즈 매핑."""
        assert PDCACycleEngine._sub_to_phase("P1") == "plan"
        assert PDCACycleEngine._sub_to_phase("D3") == "do"
        assert PDCACycleEngine._sub_to_phase("C2") == "check"
        assert PDCACycleEngine._sub_to_phase("A4") == "act"
