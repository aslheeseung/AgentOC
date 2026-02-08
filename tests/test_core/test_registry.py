"""core/registry.py 테스트."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from matsci_builder.config.schema import AgentsConfig, MatSciConfig
from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import BaseLLMProvider, ToolDefinition
from matsci_builder.core.registry import (
    AGENT_CLASS_MAP,
    AgentNotFoundError,
    AgentRegistry,
    RegistryError,
)


# ──────────────────────────────────────────────
# Test Helpers
# ──────────────────────────────────────────────


class DummyAgent(BaseAgent):
    """테스트용 Agent."""

    name = "dummy"
    description = "테스트 더미 에이전트"
    category = "test"

    def _register_tools(self) -> None:
        pass

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"action": action, "status": "done"}


class AnotherAgent(BaseAgent):
    """또 다른 테스트 Agent."""

    name = "another"
    description = "또 다른 에이전트"
    category = "test"

    def _register_tools(self) -> None:
        self.register_tool(ToolDefinition(name="tool_a", description="A", parameters={}))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"result": "ok"}


# ──────────────────────────────────────────────
# AgentRegistry Tests
# ──────────────────────────────────────────────


class TestAgentRegistry:
    """AgentRegistry 테스트."""

    @pytest.fixture
    def config(self) -> MatSciConfig:
        return MatSciConfig(project_name="test-project")

    @pytest.fixture
    def mock_llm(self) -> BaseLLMProvider:
        return AsyncMock(spec=BaseLLMProvider)

    def test_registry_creation(self, config):
        """AgentRegistry 생성."""
        registry = AgentRegistry(config)
        assert registry.config == config
        assert registry.list_names() == []

    def test_register_agent(self, config, mock_llm):
        """register()로 Agent 등록."""
        registry = AgentRegistry(config)
        agent = DummyAgent(llm=mock_llm, config=config)
        registry.register("dummy", agent)
        assert registry.has("dummy")

    def test_get_agent(self, config, mock_llm):
        """get()으로 조회."""
        registry = AgentRegistry(config)
        agent = DummyAgent(llm=mock_llm, config=config)
        registry.register("dummy", agent)
        result = registry.get("dummy")
        assert result.name == "dummy"

    def test_get_not_found(self, config):
        """없는 Agent 조회 시 AgentNotFoundError."""
        registry = AgentRegistry(config)
        with pytest.raises(AgentNotFoundError, match="nonexistent"):
            registry.get("nonexistent")

    def test_has(self, config, mock_llm):
        """has() 존재 확인."""
        registry = AgentRegistry(config)
        assert registry.has("dummy") is False
        agent = DummyAgent(llm=mock_llm, config=config)
        registry.register("dummy", agent)
        assert registry.has("dummy") is True

    def test_list_available(self, config, mock_llm):
        """list_available() capabilities."""
        registry = AgentRegistry(config)
        agent1 = DummyAgent(llm=mock_llm, config=config)
        agent2 = AnotherAgent(llm=mock_llm, config=config)
        registry.register("dummy", agent1)
        registry.register("another", agent2)

        caps = registry.list_available()
        assert len(caps) == 2
        names = {c["name"] for c in caps}
        assert names == {"dummy", "another"}

    def test_list_names(self, config, mock_llm):
        """list_names() 이름 목록."""
        registry = AgentRegistry(config)
        agent = DummyAgent(llm=mock_llm, config=config)
        registry.register("dummy", agent)
        assert registry.list_names() == ["dummy"]

    def test_build_all_empty_map(self, config, mock_llm):
        """AGENT_CLASS_MAP 비어있을 때 build_all()은 아무 것도 안 함."""
        with patch.dict(AGENT_CLASS_MAP, {}, clear=True):
            registry = AgentRegistry(config)
            registry.build_all(llm=mock_llm)
            assert registry.list_names() == []

    def test_build_all_with_agents(self, config, mock_llm):
        """AGENT_CLASS_MAP에 Agent 있을 때 build_all()."""
        config.agents = AgentsConfig(core=["dummy", "another"])
        with patch.dict(AGENT_CLASS_MAP, {"dummy": DummyAgent, "another": AnotherAgent}, clear=True):
            registry = AgentRegistry(config)
            registry.build_all(llm=mock_llm)
            assert registry.has("dummy")
            assert registry.has("another")
            assert len(registry.list_names()) == 2


class TestRegistryErrors:
    """에러 클래스 테스트."""

    def test_error_hierarchy(self):
        """AgentNotFoundError가 RegistryError 하위 클래스."""
        assert issubclass(AgentNotFoundError, RegistryError)

    def test_error_message(self):
        """에러 메시지 설정."""
        err = AgentNotFoundError("test agent")
        assert "test agent" in str(err)
