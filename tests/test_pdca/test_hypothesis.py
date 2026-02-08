"""pdca/hypothesis.py 테스트."""

import pytest

from matsci_builder.memory.research_card import Hypothesis, HypothesisStatus
from matsci_builder.pdca.hypothesis import HypothesisManager, SuccessCriterion


class TestSuccessCriterion:
    """SuccessCriterion 테스트."""

    def test_within_percent(self):
        """tolerance % 평가."""
        sc = SuccessCriterion(metric="kappa", target=150.0, tolerance="5%")
        assert sc.evaluate(148.0) is True   # within 7.5
        assert sc.evaluate(160.0) is False  # 10 > 7.5

    def test_less_than(self):
        """less_than 비교."""
        sc = SuccessCriterion(metric="mae", target=10.0, comparator="less_than")
        assert sc.evaluate(8.0) is True
        assert sc.evaluate(12.0) is False

    def test_greater_than(self):
        """greater_than 비교."""
        sc = SuccessCriterion(metric="r2", target=0.9, comparator="greater_than")
        assert sc.evaluate(0.95) is True
        assert sc.evaluate(0.8) is False

    def test_absolute_tolerance(self):
        """절대값 tolerance (예: '10 meV/atom')."""
        sc = SuccessCriterion(
            metric="energy_mae", target=20.0, tolerance="10 meV/atom"
        )
        assert sc.evaluate(25.0) is True   # |25-20|=5 <= 10
        assert sc.evaluate(35.0) is False  # |35-20|=15 > 10


class TestHypothesisManager:
    """HypothesisManager 테스트."""

    async def test_propose(self):
        """새 가설 생성."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "Si kappa > 100 W/mK")
        assert hyp.status == HypothesisStatus.PROPOSED
        assert hyp.statement == "Si kappa > 100 W/mK"
        assert hyp.id is not None

    async def test_start_testing(self):
        """PROPOSED → TESTING."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "test")
        result = await mgr.start_testing(hyp)
        assert result.status == HypothesisStatus.TESTING

    async def test_add_evidence_for(self):
        """지지 증거 추가."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "test")
        evidence = {"source": "mace_md", "value": 148.5}
        result = await mgr.add_evidence(hyp, evidence, supports=True)
        assert len(result.evidence_for) == 1
        assert len(result.evidence_against) == 0

    async def test_add_evidence_against(self):
        """반대 증거 추가."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "test")
        evidence = {"source": "dft", "value": 50.0}
        result = await mgr.add_evidence(hyp, evidence, supports=False)
        assert len(result.evidence_against) == 1

    async def test_judge_confirmed(self):
        """전부 지지 → CONFIRMED."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "test")
        await mgr.add_evidence(hyp, {"v": 1}, supports=True)
        await mgr.add_evidence(hyp, {"v": 2}, supports=True)
        status = await mgr.judge(hyp)
        assert status == HypothesisStatus.CONFIRMED

    async def test_judge_rejected(self):
        """전부 반대 → REJECTED."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "test")
        await mgr.add_evidence(hyp, {"v": 1}, supports=False)
        status = await mgr.judge(hyp)
        assert status == HypothesisStatus.REJECTED

    async def test_revise(self):
        """가설 수정 → ARCHIVED + 새 가설."""
        mgr = HypothesisManager()
        hyp = await mgr.propose("card-1", "old statement")
        new_hyp = await mgr.revise(hyp, "revised statement")
        assert hyp.status == HypothesisStatus.ARCHIVED
        assert new_hyp.status == HypothesisStatus.PROPOSED
        assert new_hyp.statement == "revised statement"
        assert new_hyp.id != hyp.id
