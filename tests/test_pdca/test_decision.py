"""pdca/decision.py 테스트."""

import pytest

from matsci_builder.config.schema import PDCAConfig
from matsci_builder.memory.research_card import Hypothesis, HypothesisStatus, ResearchCard
from matsci_builder.pdca.decision import Decision, DecisionEngine, DecisionType


def _make_card(hyp_statuses: list[HypothesisStatus] | None = None) -> ResearchCard:
    """테스트용 ResearchCard."""
    card = ResearchCard(
        id="card-1",
        title="Test",
        main_question="Test?",
    )
    if hyp_statuses:
        card.hypotheses = [
            Hypothesis(id=f"h{i}", statement=f"hyp {i}", status=s)
            for i, s in enumerate(hyp_statuses)
        ]
    return card


def _make_engine() -> DecisionEngine:
    """테스트용 DecisionEngine."""
    return DecisionEngine(PDCAConfig())


class TestDecisionType:
    """DecisionType 테스트."""

    def test_decision_type_values(self):
        """enum 값 확인."""
        assert DecisionType.COMPLETE == "complete"
        assert DecisionType.REFINE == "refine"
        assert DecisionType.RETHINK == "rethink"
        assert DecisionType.PAUSE == "pause"
        assert DecisionType.ABORT == "abort"


class TestDecisionEngine:
    """DecisionEngine 테스트."""

    def test_decide_all_confirmed(self):
        """전체 CONFIRMED → COMPLETE."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.CONFIRMED, HypothesisStatus.CONFIRMED])
        decision = engine.decide(card)
        assert decision.type == DecisionType.COMPLETE
        assert decision.confidence == 1.0

    def test_decide_all_rejected(self):
        """전체 REJECTED → RETHINK."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.REJECTED, HypothesisStatus.REJECTED])
        decision = engine.decide(card)
        assert decision.type == DecisionType.RETHINK

    def test_decide_partial(self):
        """일부 PARTIAL → REFINE."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.PARTIAL, HypothesisStatus.CONFIRMED])
        decision = engine.decide(card)
        assert decision.type == DecisionType.REFINE

    def test_decide_mixed(self):
        """혼합 (CONFIRMED + REJECTED) → REFINE."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.CONFIRMED, HypothesisStatus.REJECTED])
        decision = engine.decide(card)
        assert decision.type == DecisionType.REFINE

    def test_decide_no_hypotheses(self):
        """가설 없음 → PAUSE."""
        engine = _make_engine()
        card = _make_card()
        decision = engine.decide(card)
        assert decision.type == DecisionType.PAUSE
        assert decision.confidence == 0.0

    def test_decide_testing(self):
        """TESTING 중 → PAUSE."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.TESTING])
        decision = engine.decide(card)
        assert decision.type == DecisionType.PAUSE

    def test_decision_dataclass(self):
        """Decision 필드."""
        d = Decision(
            type=DecisionType.COMPLETE,
            reasoning="All confirmed",
            confidence=1.0,
        )
        assert d.type == DecisionType.COMPLETE
        assert d.reasoning == "All confirmed"
        assert d.adjustments is None
        assert d.new_hypotheses is None

    def test_decide_reasoning_contains_info(self):
        """reasoning에 가설 정보 포함."""
        engine = _make_engine()
        card = _make_card([HypothesisStatus.CONFIRMED])
        decision = engine.decide(card)
        assert "confirmed=1" in decision.reasoning
