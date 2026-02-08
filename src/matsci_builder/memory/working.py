"""Working Memory — 인메모리 세션 내 저장소.

현재 실행 중인 대화 컨텍스트와 중간 계산 결과를 저장한다.
max_size 초과 시 LRU 방출(eviction)을 수행한다.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

import structlog

from matsci_builder.memory.store import MemoryStore

if TYPE_CHECKING:
    from matsci_builder.memory.session_mem import SessionMemory

logger = structlog.get_logger()


@dataclass
class WorkingMemoryEntry:
    """Working Memory 항목.

    Attributes:
        key: 키
        value: 값
        metadata: 메타데이터
        created_at: 생성 시각
        access_count: 접근 횟수
        last_accessed: 마지막 접근 시각
    """

    key: str
    value: Any
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    last_accessed: datetime | None = None


class WorkingMemory(MemoryStore):
    """인메모리 Working Memory.

    OrderedDict 기반으로 LRU eviction을 지원한다.
    """

    def __init__(self, max_size: int = 1000) -> None:
        """WorkingMemory를 초기화한다.

        Args:
            max_size: 최대 항목 수 (초과 시 LRU 방출)
        """
        self._store: OrderedDict[str, WorkingMemoryEntry] = OrderedDict()
        self.max_size = max_size
        self._logger = logger.bind(component="working_memory")

    async def store(self, key: str, value: Any, metadata: dict[str, Any] | None = None) -> None:
        """항목을 저장한다. max_size 초과 시 가장 오래된 항목을 방출한다.

        Args:
            key: 키
            value: 값
            metadata: 메타데이터
        """
        if key in self._store:
            self._store.move_to_end(key)

        self._store[key] = WorkingMemoryEntry(
            key=key,
            value=value,
            metadata=metadata or {},
        )

        while len(self._store) > self.max_size:
            evicted_key, _ = self._store.popitem(last=False)
            self._logger.debug("lru_eviction", evicted_key=evicted_key)

    async def retrieve(self, key: str) -> Any:
        """키로 값을 조회한다. access_count를 증가시킨다.

        Args:
            key: 조회 키

        Returns:
            값. 없으면 None.
        """
        entry = self._store.get(key)
        if entry is None:
            return None
        entry.access_count += 1
        entry.last_accessed = datetime.now()
        self._store.move_to_end(key)
        return entry.value

    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """키워드 기반으로 검색한다.

        키, 값(문자열), 메타데이터에서 쿼리 키워드를 찾는다.

        Args:
            query: 검색 키워드
            top_k: 최대 결과 수

        Returns:
            매칭된 항목 리스트
        """
        query_lower = query.lower()
        results: list[dict[str, Any]] = []

        for entry in self._store.values():
            if self._matches(entry, query_lower):
                results.append({
                    "key": entry.key,
                    "value": entry.value,
                    "metadata": entry.metadata,
                    "access_count": entry.access_count,
                })
                if len(results) >= top_k:
                    break

        return results

    async def delete(self, key: str) -> bool:
        """항목을 삭제한다.

        Args:
            key: 삭제 키

        Returns:
            삭제했으면 True
        """
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def list_keys(self, prefix: str | None = None) -> list[str]:
        """키 목록을 반환한다.

        Args:
            prefix: 접두사 필터

        Returns:
            키 리스트
        """
        if prefix:
            return [k for k in self._store if k.startswith(prefix)]
        return list(self._store.keys())

    def get_context(self, agent_name: str) -> list[WorkingMemoryEntry]:
        """특정 Agent 관련 컨텍스트를 추출한다.

        Args:
            agent_name: Agent 이름

        Returns:
            해당 Agent 관련 항목 리스트
        """
        return [
            entry
            for entry in self._store.values()
            if entry.metadata.get("agent") == agent_name
        ]

    async def flush_to_session(self, session_mem: SessionMemory) -> int:
        """Working Memory 내용을 Session Memory로 이관한다.

        Args:
            session_mem: Session Memory 인스턴스

        Returns:
            이관된 항목 수
        """
        count = 0
        for entry in self._store.values():
            await session_mem.store(
                key=entry.key,
                value=entry.value,
                metadata=entry.metadata,
            )
            count += 1
        self._logger.info("flushed_to_session", count=count)
        return count

    @staticmethod
    def _matches(entry: WorkingMemoryEntry, query_lower: str) -> bool:
        """항목이 쿼리와 매칭되는지 확인한다."""
        if query_lower in entry.key.lower():
            return True
        if isinstance(entry.value, str) and query_lower in entry.value.lower():
            return True
        for v in entry.metadata.values():
            if isinstance(v, str) and query_lower in v.lower():
                return True
        return False
