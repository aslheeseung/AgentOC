"""memory/longterm.py 테스트."""

import pytest

from matsci_builder.memory.longterm import LongTermMemory


@pytest.fixture
async def ltm():
    """Ephemeral ChromaDB 기반 LongTermMemory."""
    mem = LongTermMemory(persist_dir="/tmp/test_vectordb")
    await mem.init()
    return mem


class TestLongTermMemory:
    """LongTermMemory 테스트."""

    async def test_init_collections(self, ltm):
        """4개 collection 초기화."""
        assert len(ltm._collections) == 4
        assert "research_results" in ltm._collections
        assert "literature" in ltm._collections
        assert "lessons_learned" in ltm._collections
        assert "agent_outputs" in ltm._collections

    async def test_store_and_search(self, ltm):
        """저장 + 검색."""
        await ltm.store(
            "doc1",
            "Silicon thermal conductivity simulation results",
            metadata={"collection": "research_results", "card_id": "c1"},
        )
        results = await ltm.search("silicon thermal", top_k=3)
        assert len(results) >= 1
        assert results[0]["document"] == "Silicon thermal conductivity simulation results"

    async def test_store_lesson(self, ltm):
        """교훈 저장."""
        await ltm.store_lesson(
            lesson="MACE large checkpoint이 더 정확하다",
            card_id="c1",
            category="mlip",
        )
        results = await ltm.search(
            "MACE checkpoint", collection_name="lessons_learned"
        )
        assert len(results) >= 1

    async def test_delete(self, ltm):
        """삭제."""
        await ltm.store("del_doc", "to be deleted", metadata={"collection": "research_results"})
        assert await ltm.delete("del_doc") is True
        result = await ltm.retrieve("del_doc")
        assert result is None

    async def test_list_keys(self, ltm):
        """키 목록."""
        await ltm.store("key_a", "doc a", metadata={"collection": "literature"})
        await ltm.store("key_b", "doc b", metadata={"collection": "literature"})
        keys = await ltm.list_keys(prefix="key_")
        assert len(keys) >= 2

    async def test_persist(self, ltm):
        """영구 저장 (에러 없이 호출 가능)."""
        await ltm.persist()
