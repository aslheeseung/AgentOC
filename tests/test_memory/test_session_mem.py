"""memory/session_mem.py 테스트."""

import uuid
from datetime import datetime

import pytest

from matsci_builder.memory.research_card import (
    Hypothesis,
    HypothesisStatus,
    ResearchCard,
    SessionSummary,
)
from matsci_builder.memory.session_mem import SessionMemory


@pytest.fixture
async def session_mem(tmp_path):
    """임시 SQLite DB로 SessionMemory 생성."""
    db_path = str(tmp_path / "test_session.db")
    mem = SessionMemory(db_path)
    await mem.init_db()
    yield mem
    await mem.close()


class TestSessionMemoryInit:
    """초기화 테스트."""

    async def test_init_db(self, tmp_path):
        """테이블 생성."""
        db_path = str(tmp_path / "init_test.db")
        mem = SessionMemory(db_path)
        await mem.init_db()
        # kv_store 테이블이 존재하는지 확인
        keys = await mem.list_keys()
        assert keys == []
        await mem.close()


class TestSessionMemoryKV:
    """키-값 저장소 테스트."""

    async def test_store_retrieve(self, session_mem):
        """일반 key-value 저장/조회."""
        await session_mem.store("test_key", {"data": "hello"})
        result = await session_mem.retrieve("test_key")
        assert result == {"data": "hello"}

    async def test_retrieve_not_found(self, session_mem):
        """없는 키 조회."""
        result = await session_mem.retrieve("nonexistent")
        assert result is None

    async def test_delete(self, session_mem):
        """삭제."""
        await session_mem.store("key1", "value1")
        assert await session_mem.delete("key1") is True
        assert await session_mem.retrieve("key1") is None
        assert await session_mem.delete("key1") is False

    async def test_list_keys(self, session_mem):
        """키 목록."""
        await session_mem.store("sim_a", "a")
        await session_mem.store("sim_b", "b")
        await session_mem.store("ml_c", "c")
        keys = await session_mem.list_keys()
        assert len(keys) == 3
        sim_keys = await session_mem.list_keys(prefix="sim_")
        assert len(sim_keys) == 2


class TestSessionMemoryCards:
    """Research Card 테스트."""

    async def test_save_get_card(self, session_mem):
        """Research Card 저장/조회."""
        card = ResearchCard(
            id="card-1",
            title="Si 열전도율",
            main_question="Si의 열전도율은?",
        )
        await session_mem.save_card(card)
        result = await session_mem.get_card("card-1")
        assert result is not None
        assert result.title == "Si 열전도율"
        assert result.status == "active"

    async def test_get_card_not_found(self, session_mem):
        """없는 카드."""
        result = await session_mem.get_card("nonexistent")
        assert result is None

    async def test_get_active_cards(self, session_mem):
        """active 카드만 조회."""
        card1 = ResearchCard(id="c1", title="Active", main_question="Q1")
        card2 = ResearchCard(id="c2", title="Completed", main_question="Q2", status="completed")
        await session_mem.save_card(card1)
        await session_mem.save_card(card2)
        active = await session_mem.get_active_cards()
        assert len(active) == 1
        assert active[0].id == "c1"

    async def test_update_card_phase(self, session_mem):
        """phase 업데이트."""
        card = ResearchCard(id="c1", title="T", main_question="Q")
        await session_mem.save_card(card)
        await session_mem.update_card_phase("c1", "do", "D2")
        updated = await session_mem.get_card("c1")
        assert updated is not None
        assert updated.current_phase == "do"
        assert updated.current_sub_phase == "D2"


class TestSessionMemoryHypotheses:
    """Hypothesis 테스트."""

    async def test_save_get_hypotheses(self, session_mem):
        """Hypothesis 저장/조회."""
        card = ResearchCard(id="c1", title="T", main_question="Q")
        await session_mem.save_card(card)

        hyp = Hypothesis(
            id="h1",
            statement="MACE가 정확하다",
            status=HypothesisStatus.PROPOSED,
        )
        hyp.card_id = "c1"  # type: ignore[attr-defined]
        await session_mem.save_hypothesis(hyp)

        hyps = await session_mem.get_hypotheses("c1")
        assert len(hyps) == 1
        assert hyps[0].statement == "MACE가 정확하다"
        assert hyps[0].status == HypothesisStatus.PROPOSED

    async def test_update_hypothesis_status(self, session_mem):
        """상태 업데이트."""
        card = ResearchCard(id="c1", title="T", main_question="Q")
        await session_mem.save_card(card)

        hyp = Hypothesis(
            id="h1",
            statement="test",
            status=HypothesisStatus.PROPOSED,
        )
        hyp.card_id = "c1"  # type: ignore[attr-defined]
        await session_mem.save_hypothesis(hyp)
        await session_mem.update_hypothesis_status("h1", "confirmed")

        hyps = await session_mem.get_hypotheses("c1")
        assert hyps[0].status == HypothesisStatus.CONFIRMED


class TestSessionMemorySummary:
    """Session Summary 테스트."""

    async def test_session_summary(self, session_mem):
        """세션 요약 저장/조회."""
        summary = SessionSummary(
            id=str(uuid.uuid4()),
            session_start=datetime.now(),
            session_end=datetime.now(),
            summary="첫 세션 요약",
            active_card_ids=["c1"],
            key_decisions=["MACE 사용"],
            next_steps=["D2 실행"],
        )
        await session_mem.save_session_summary(summary)
        result = await session_mem.get_last_session()
        assert result is not None
        assert result.summary == "첫 세션 요약"
        assert result.active_card_ids == ["c1"]
