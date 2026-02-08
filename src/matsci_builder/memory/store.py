"""메모리 저장소 인터페이스.

모든 메모리 계층(Working, Session, Long-term)이 구현해야 하는
통일된 인터페이스를 정의한다.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MemoryStore(ABC):
    """메모리 저장소 추상 기본 클래스.

    Working Memory, Session Memory, Long-term Memory가 이 인터페이스를 구현한다.
    """

    @abstractmethod
    async def store(self, key: str, value: Any, metadata: dict[str, Any] | None = None) -> None:
        """키-값 쌍을 저장한다.

        Args:
            key: 저장 키
            value: 저장 값
            metadata: 분류/필터링용 메타데이터
        """

    @abstractmethod
    async def retrieve(self, key: str) -> Any:
        """키로 값을 조회한다.

        Args:
            key: 조회 키

        Returns:
            저장된 값. 없으면 None.
        """

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """쿼리로 검색한다.

        Args:
            query: 검색 쿼리 (키워드 또는 시맨틱)
            top_k: 반환할 최대 결과 수

        Returns:
            검색 결과 리스트
        """

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """키로 삭제한다.

        Args:
            key: 삭제할 키

        Returns:
            삭제했으면 True, 없었으면 False
        """

    @abstractmethod
    async def list_keys(self, prefix: str | None = None) -> list[str]:
        """키 목록을 조회한다.

        Args:
            prefix: 키 접두사 필터 (선택)

        Returns:
            키 리스트
        """
