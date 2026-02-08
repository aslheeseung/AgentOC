"""core/base_agent.py 테스트."""

from typing import Any
from unittest.mock import AsyncMock

import pytest

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import (
    BaseLLMProvider,
    LLMResponse,
    ToolDefinition,
)


# ──────────────────────────────────────────────
# 테스트용 구체 Agent
# ──────────────────────────────────────────────


class DummyAgent(BaseAgent):
    """테스트용 구체 Agent."""

    name = "dummy"
    description = "A dummy agent for testing"
    category = "test"

    def _register_tools(self) -> None:
        """테스트 도구 등록."""
        self.register_tool(
            ToolDefinition(
                name="dummy_tool",
                description="A dummy tool",
                parameters={"type": "object", "properties": {}},
            )
        )

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """더미 실행."""
        return {"action": action, "status": "done"}


class NoToolAgent(BaseAgent):
    """도구 없는 테스트용 Agent."""

    name = "no_tool"
    description = "Agent without tools"
    category = "test"

    def _register_tools(self) -> None:
        pass

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"action": action}


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────


@pytest.fixture
def mock_llm() -> BaseLLMProvider:
    """Mock LLM Provider."""
    llm = AsyncMock(spec=BaseLLMProvider)
    llm.generate = AsyncMock(
        return_value=LLMResponse(content="test response", input_tokens=10, output_tokens=5)
    )
    llm.generate_with_tools = AsyncMock(
        return_value=LLMResponse(content="tool response", input_tokens=15, output_tokens=8)
    )
    return llm


@pytest.fixture
def config() -> MatSciConfig:
    return MatSciConfig(project_name="test-project")


@pytest.fixture
def agent(mock_llm: BaseLLMProvider, config: MatSciConfig) -> DummyAgent:
    return DummyAgent(llm=mock_llm, config=config)


@pytest.fixture
def no_tool_agent(mock_llm: BaseLLMProvider, config: MatSciConfig) -> NoToolAgent:
    return NoToolAgent(llm=mock_llm, config=config)


# ──────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────


class TestBaseAgent:
    """BaseAgent 테스트."""

    def test_concrete_agent_creation(self, agent: DummyAgent):
        """구체 Agent 인스턴스가 정상 생성된다."""
        assert agent is not None
        assert isinstance(agent, BaseAgent)

    def test_agent_name_and_category(self, agent: DummyAgent):
        """name, description, category가 올바르게 설정된다."""
        assert agent.name == "dummy"
        assert agent.description == "A dummy agent for testing"
        assert agent.category == "test"

    def test_register_tool(self, agent: DummyAgent):
        """_register_tools()에서 등록한 도구가 _tools에 포함된다."""
        assert "dummy_tool" in agent._tools
        assert agent._tools["dummy_tool"].name == "dummy_tool"

    def test_register_additional_tool(self, agent: DummyAgent):
        """register_tool()로 추가 도구를 등록할 수 있다."""
        new_tool = ToolDefinition(
            name="extra_tool",
            description="An extra tool",
            parameters={"type": "object"},
        )
        agent.register_tool(new_tool)
        assert "extra_tool" in agent._tools

    def test_get_capabilities(self, agent: DummyAgent):
        """get_capabilities()가 올바른 형식을 반환한다."""
        caps = agent.get_capabilities()
        assert caps["name"] == "dummy"
        assert caps["description"] == "A dummy agent for testing"
        assert caps["category"] == "test"
        assert isinstance(caps["tools"], list)

    def test_get_capabilities_with_tools(self, agent: DummyAgent):
        """도구가 capabilities의 tools 목록에 포함된다."""
        caps = agent.get_capabilities()
        assert "dummy_tool" in caps["tools"]

    async def test_call_llm_without_tools(self, agent: DummyAgent, mock_llm):
        """use_tools=False일 때 generate()가 호출된다."""
        response = await agent.call_llm("test prompt")
        mock_llm.generate.assert_called_once_with(prompt="test prompt", system=None)
        assert response.content == "test response"

    async def test_call_llm_with_tools(self, agent: DummyAgent, mock_llm):
        """use_tools=True일 때 generate_with_tools()가 호출된다."""
        response = await agent.call_llm("test prompt", use_tools=True)
        mock_llm.generate_with_tools.assert_called_once()
        assert response.content == "tool response"

    async def test_call_llm_with_tools_but_no_tools_registered(
        self, no_tool_agent: NoToolAgent, mock_llm
    ):
        """도구가 없을 때 use_tools=True여도 generate()가 호출된다."""
        await no_tool_agent.call_llm("test prompt", use_tools=True)
        mock_llm.generate.assert_called_once()

    async def test_call_llm_with_system(self, agent: DummyAgent, mock_llm):
        """system 프롬프트가 전달된다."""
        await agent.call_llm("test prompt", system="you are helpful")
        mock_llm.generate.assert_called_once_with(
            prompt="test prompt", system="you are helpful"
        )

    async def test_execute(self, agent: DummyAgent):
        """execute()가 결과를 반환한다."""
        result = await agent.execute("test_action", {"key": "value"})
        assert result["action"] == "test_action"
        assert result["status"] == "done"

    def test_cannot_instantiate_base_agent(self, mock_llm, config):
        """BaseAgent를 직접 인스턴스화할 수 없다."""
        with pytest.raises(TypeError):
            BaseAgent(llm=mock_llm, config=config)
