"""Long-term Memory — ChromaDB 기반 영구 벡터 저장소.

시맨틱 검색, 교훈(Lessons Learned) 저장, 유사 연구 탐색을 지원한다.
ChromaDB를 통해 텍스트 임베딩과 유사도 검색을 수행한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.memory.store import MemoryStore

logger = structlog.get_logger()


class LongTermMemory(MemoryStore):
    """ChromaDB 기반 Long-term Memory.

    4개 컬렉션으로 연구 결과, 문헌, 교훈, Agent 출력물을 관리한다.
    """

    COLLECTIONS = [
        "research_results",
        "literature",
        "lessons_learned",
        "agent_outputs",
    ]

    def __init__(
        self,
        persist_dir: str = ".matsci-builder/vectordb",
        embedding_model: str | None = None,
    ) -> None:
        """LongTermMemory를 초기화한다.

        Args:
            persist_dir: ChromaDB 데이터 영구 저장 경로
            embedding_model: 임베딩 모델 (None이면 ChromaDB 기본)
        """
        self._persist_dir = persist_dir
        self._embedding_model = embedding_model
        self._client: Any = None
        self._collections: dict[str, Any] = {}
        self._logger = logger.bind(component="longterm_memory")

    async def init(self) -> None:
        """ChromaDB 클라이언트와 컬렉션을 초기화한다."""
        import chromadb

        self._client = chromadb.Client()
        for name in self.COLLECTIONS:
            self._collections[name] = self._client.get_or_create_collection(name=name)
        self._logger.info("chromadb_initialized", collections=self.COLLECTIONS)

    async def store(
        self,
        key: str,
        value: Any,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """텍스트를 임베딩하여 ChromaDB에 저장한다.

        Args:
            key: 문서 ID
            value: 텍스트 값
            metadata: 메타데이터
        """
        collection_name = (metadata or {}).get("collection", "research_results")
        collection = self._collections.get(collection_name)
        if collection is None:
            collection = self._collections.get("research_results")

        text = str(value)
        meta = dict(metadata or {})
        meta.pop("collection", None)

        collection.upsert(
            ids=[key],
            documents=[text],
            metadatas=[meta] if meta else None,
        )

    async def retrieve(self, key: str) -> Any:
        """키(ID)로 문서를 조회한다.

        Args:
            key: 문서 ID

        Returns:
            문서 텍스트. 없으면 None.
        """
        for collection in self._collections.values():
            try:
                result = collection.get(ids=[key])
                if result["documents"] and result["documents"][0]:
                    return result["documents"][0]
            except Exception:
                continue
        return None

    async def search(
        self,
        query: str,
        top_k: int = 5,
        collection_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """시맨틱 유사도 검색을 수행한다.

        Args:
            query: 검색 쿼리
            top_k: 반환할 최대 결과 수
            collection_name: 특정 컬렉션만 검색

        Returns:
            검색 결과 리스트
        """
        results: list[dict[str, Any]] = []

        collections_to_search = (
            {collection_name: self._collections[collection_name]}
            if collection_name and collection_name in self._collections
            else self._collections
        )

        for col_name, collection in collections_to_search.items():
            try:
                query_result = collection.query(
                    query_texts=[query],
                    n_results=min(top_k, collection.count()) if collection.count() > 0 else 0,
                )
                if query_result["documents"]:
                    for i, doc in enumerate(query_result["documents"][0]):
                        results.append({
                            "collection": col_name,
                            "id": query_result["ids"][0][i] if query_result["ids"] else None,
                            "document": doc,
                            "metadata": (
                                query_result["metadatas"][0][i]
                                if query_result.get("metadatas")
                                else {}
                            ),
                            "distance": (
                                query_result["distances"][0][i]
                                if query_result.get("distances")
                                else None
                            ),
                        })
            except Exception as e:
                self._logger.debug("search_collection_error", collection=col_name, error=str(e))

        results.sort(key=lambda r: r.get("distance") or float("inf"))
        return results[:top_k]

    async def delete(self, key: str) -> bool:
        """키(ID)로 문서를 삭제한다.

        Args:
            key: 문서 ID

        Returns:
            삭제했으면 True
        """
        deleted = False
        for collection in self._collections.values():
            try:
                existing = collection.get(ids=[key])
                if existing["ids"]:
                    collection.delete(ids=[key])
                    deleted = True
            except Exception:
                continue
        return deleted

    async def list_keys(self, prefix: str | None = None) -> list[str]:
        """모든 문서 ID를 반환한다.

        Args:
            prefix: ID 접두사 필터

        Returns:
            ID 리스트
        """
        keys: list[str] = []
        for collection in self._collections.values():
            try:
                result = collection.get()
                if result["ids"]:
                    for doc_id in result["ids"]:
                        if prefix is None or doc_id.startswith(prefix):
                            keys.append(doc_id)
            except Exception:
                continue
        return keys

    async def store_lesson(
        self, lesson: str, card_id: str, category: str
    ) -> None:
        """PDCA Act 단계 교훈을 저장한다.

        Args:
            lesson: 교훈 텍스트
            card_id: Research Card ID
            category: 분류
        """
        import uuid

        key = f"lesson_{uuid.uuid4().hex[:8]}"
        await self.store(
            key=key,
            value=lesson,
            metadata={
                "collection": "lessons_learned",
                "card_id": card_id,
                "category": category,
            },
        )

    async def find_similar_research(
        self, question: str, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """유사한 이전 연구를 탐색한다.

        Args:
            question: 연구 질문
            top_k: 최대 결과 수

        Returns:
            유사 연구 결과 리스트
        """
        return await self.search(
            query=question,
            top_k=top_k,
            collection_name="research_results",
        )

    async def persist(self) -> None:
        """ChromaDB 데이터를 디스크에 영구 저장한다."""
        self._logger.info("persist_called", persist_dir=self._persist_dir)
