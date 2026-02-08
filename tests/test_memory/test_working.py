"""memory/working.py 테스트."""

from datetime import datetime

import pytest

from matsci_builder.memory.working import WorkingMemory, WorkingMemoryEntry


class TestWorkingMemoryEntry:
    """WorkingMemoryEntry 테스트."""

    def test_entry_dataclass(self):
        """WorkingMemoryEntry 필드 확인."""
        entry = WorkingMemoryEntry(key="test", value="data")
        assert entry.key == "test"
        assert entry.value == "data"
        assert entry.metadata == {}
        assert isinstance(entry.created_at, datetime)
        assert entry.access_count == 0
        assert entry.last_accessed is None


class TestWorkingMemory:
    """WorkingMemory 테스트."""

    @pytest.fixture
    def memory(self) -> WorkingMemory:
        return WorkingMemory(max_size=5)

    async def test_store_and_retrieve(self, memory):
        """저장 + 조회."""
        await memory.store("key1", "value1")
        result = await memory.retrieve("key1")
        assert result == "value1"

    async def test_retrieve_not_found(self, memory):
        """없는 키 조회 시 None."""
        result = await memory.retrieve("nonexistent")
        assert result is None

    async def test_lru_eviction(self, memory):
        """max_size 초과 시 LRU 방출."""
        for i in range(7):
            await memory.store(f"key{i}", f"value{i}")
        # max_size=5이므로 key0, key1 방출됨
        assert await memory.retrieve("key0") is None
        assert await memory.retrieve("key1") is None
        assert await memory.retrieve("key2") is not None

    async def test_search_keyword(self, memory):
        """키워드 기반 검색."""
        await memory.store("sim_result", "Si phonon calculation")
        await memory.store("ml_data", "training dataset")
        results = await memory.search("phonon")
        assert len(results) == 1
        assert results[0]["key"] == "sim_result"

    async def test_delete(self, memory):
        """삭제."""
        await memory.store("key1", "value1")
        assert await memory.delete("key1") is True
        assert await memory.retrieve("key1") is None
        assert await memory.delete("key1") is False

    async def test_list_keys(self, memory):
        """전체/prefix 키 목록."""
        await memory.store("sim_a", "a")
        await memory.store("sim_b", "b")
        await memory.store("ml_c", "c")

        all_keys = await memory.list_keys()
        assert len(all_keys) == 3

        sim_keys = await memory.list_keys(prefix="sim_")
        assert len(sim_keys) == 2

    async def test_get_context(self, memory):
        """agent_name으로 필터."""
        await memory.store("a1", "data1", metadata={"agent": "planner"})
        await memory.store("a2", "data2", metadata={"agent": "router"})
        await memory.store("a3", "data3", metadata={"agent": "planner"})

        context = memory.get_context("planner")
        assert len(context) == 2
        assert all(e.metadata["agent"] == "planner" for e in context)

    async def test_access_count(self, memory):
        """retrieve 시 access_count 증가."""
        await memory.store("key1", "value1")
        await memory.retrieve("key1")
        await memory.retrieve("key1")
        entry = memory._store["key1"]
        assert entry.access_count == 2
        assert entry.last_accessed is not None
