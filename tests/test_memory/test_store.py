"""memory/store.py 테스트."""

from typing import Any

import pytest

from matsci_builder.memory.store import MemoryStore


class TestMemoryStore:
    """MemoryStore ABC 테스트."""

    def test_cannot_instantiate(self):
        """ABC 직접 인스턴스화 불가."""
        with pytest.raises(TypeError):
            MemoryStore()  # type: ignore[abstract]

    def test_has_abstract_methods(self):
        """5개 추상 메서드 확인."""
        abstract_methods = MemoryStore.__abstractmethods__
        assert "store" in abstract_methods
        assert "retrieve" in abstract_methods
        assert "search" in abstract_methods
        assert "delete" in abstract_methods
        assert "list_keys" in abstract_methods

    def test_concrete_implementation(self):
        """구체 클래스가 인터페이스 구현 가능."""

        class ConcreteMemory(MemoryStore):
            async def store(self, key: str, value: Any, metadata: dict | None = None) -> None:
                pass

            async def retrieve(self, key: str) -> Any:
                return None

            async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
                return []

            async def delete(self, key: str) -> bool:
                return False

            async def list_keys(self, prefix: str | None = None) -> list[str]:
                return []

        mem = ConcreteMemory()
        assert isinstance(mem, MemoryStore)
