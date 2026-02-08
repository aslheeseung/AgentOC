"""memory/research_card.py 테스트."""

from datetime import datetime

import pytest

from matsci_builder.memory.research_card import (
    Hypothesis,
    HypothesisStatus,
    PDCACycleRecord,
    ResearchCard,
    ResearchCardManager,
    SessionSummary,
)
from matsci_builder.memory.session_mem import SessionMemory


class TestDataModels:
    """데이터 모델 테스트."""

    def test_research_card_creation(self):
        """ResearchCard 기본 생성."""
        card = ResearchCard(
            id="test-1",
            title="Si 열전도율",
            main_question="Si의 열전도율은?",
        )
        assert card.id == "test-1"
        assert card.status == "active"
        assert card.current_phase == "plan"
        assert card.current_sub_phase == "P1"
        assert card.cycle_number == 1
        assert card.hypotheses == []
        assert isinstance(card.created_at, datetime)

    def test_hypothesis_creation(self):
        """Hypothesis 생성."""
        hyp = Hypothesis(
            id="h-1",
            statement="MACE-MP-0 large가 정확하다",
            status=HypothesisStatus.PROPOSED,
        )
        assert hyp.id == "h-1"
        assert hyp.confidence == 0.0
        assert hyp.evidence_for == []

    def test_hypothesis_status_enum(self):
        """HypothesisStatus 7개 값 확인."""
        assert HypothesisStatus.PROPOSED == "proposed"
        assert HypothesisStatus.TESTING == "testing"
        assert HypothesisStatus.CONFIRMED == "confirmed"
        assert HypothesisStatus.PARTIAL == "partial"
        assert HypothesisStatus.REJECTED == "rejected"
        assert HypothesisStatus.REVISED == "revised"
        assert HypothesisStatus.ARCHIVED == "archived"

    def test_pdca_cycle_record(self):
        """PDCACycleRecord 생성."""
        record = PDCACycleRecord(
            id="cycle-1",
            card_id="card-1",
            cycle_number=1,
            phase_data={"plan": "done"},
        )
        assert record.card_id == "card-1"
        assert record.compute_cost == 0.0

    def test_session_summary(self):
        """SessionSummary 생성."""
        summary = SessionSummary(
            id="s-1",
            session_start=datetime.now(),
            summary="세션 요약",
            active_card_ids=["c1", "c2"],
        )
        assert summary.id == "s-1"
        assert len(summary.active_card_ids) == 2
        assert summary.session_end is None


class TestResearchCardManager:
    """ResearchCardManager 테스트."""

    @pytest.fixture
    async def session_mem(self, tmp_path):
        db_path = str(tmp_path / "test_mgr.db")
        mem = SessionMemory(db_path)
        await mem.init_db()
        yield mem
        await mem.close()

    @pytest.fixture
    def manager(self, session_mem) -> ResearchCardManager:
        return ResearchCardManager(session_mem)

    async def test_manager_create(self, manager):
        """ResearchCardManager.create()."""
        card = await manager.create("Si 연구", "Si의 열전도율은?")
        assert card.title == "Si 연구"
        assert card.status == "active"
        assert card.id is not None

    async def test_manager_get_active(self, manager):
        """활성 카드 조회."""
        await manager.create("Card 1", "Q1")
        await manager.create("Card 2", "Q2")
        active = await manager.get_active()
        assert len(active) == 2

    async def test_manager_update_phase(self, manager, session_mem):
        """phase 업데이트."""
        card = await manager.create("Test", "Q")
        await manager.update_phase(card.id, "do", "D1")
        updated = await session_mem.get_card(card.id)
        assert updated is not None
        assert updated.current_phase == "do"
        assert updated.current_sub_phase == "D1"
