"""core/llm_provider.py 테스트."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from matsci_builder.config.schema import LLMConfig, LLMProvider as LLMProviderEnum
from matsci_builder.core.llm_provider import (
    AnthropicProvider,
    BaseLLMProvider,
    FallbackLLMProvider,
    LLMConnectionError,
    LLMProviderError,
    LLMProviderFactory,
    LLMResponse,
    OllamaProvider,
    OpenAIProvider,
    ToolCall,
    ToolDefinition,
    create_llm_provider,
)


# ──────────────────────────────────────────────
# Dataclass Tests
# ──────────────────────────────────────────────


class TestDataclasses:
    """데이터 클래스 테스트."""

    def test_llm_response_defaults(self):
        """LLMResponse 기본값 확인."""
        resp = LLMResponse(content="hello")
        assert resp.content == "hello"
        assert resp.tool_calls == []
        assert resp.input_tokens == 0
        assert resp.output_tokens == 0
        assert resp.model == ""
        assert resp.stop_reason is None

    def test_llm_response_with_values(self):
        """LLMResponse 전체 값 설정."""
        resp = LLMResponse(
            content="hi",
            tool_calls=[ToolCall(id="1", name="t", arguments={})],
            input_tokens=100,
            output_tokens=50,
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
        )
        assert resp.input_tokens == 100
        assert len(resp.tool_calls) == 1

    def test_tool_definition(self):
        """ToolDefinition 필드 확인."""
        td = ToolDefinition(
            name="my_tool",
            description="desc",
            parameters={"type": "object"},
        )
        assert td.name == "my_tool"
        assert td.description == "desc"

    def test_tool_call(self):
        """ToolCall 필드 확인."""
        tc = ToolCall(id="call_123", name="my_tool", arguments={"x": 1})
        assert tc.id == "call_123"
        assert tc.arguments == {"x": 1}


# ──────────────────────────────────────────────
# Provider Creation Tests
# ──────────────────────────────────────────────


class TestProviderCreation:
    """Provider 생성 테스트."""

    def test_anthropic_provider_creation(self, monkeypatch):
        """API key가 있으면 AnthropicProvider 생성 성공."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        config = LLMConfig(provider=LLMProviderEnum.ANTHROPIC)

        mock_module = MagicMock()
        mock_module.AsyncAnthropic = MagicMock()
        with patch.dict("sys.modules", {"anthropic": mock_module}):
            provider = AnthropicProvider(config)
            assert provider.model == "claude-sonnet-4-20250514"

    def test_anthropic_provider_missing_key(self, monkeypatch):
        """API key가 없으면 LLMProviderError."""
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        config = LLMConfig(provider=LLMProviderEnum.ANTHROPIC)
        with pytest.raises(LLMProviderError, match="ANTHROPIC_API_KEY"):
            AnthropicProvider(config)

    def test_openai_provider_creation(self, monkeypatch):
        """API key가 있으면 OpenAIProvider 생성 성공."""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        config = LLMConfig(
            provider=LLMProviderEnum.OPENAI,
            model="gpt-4o",
            api_key_env="OPENAI_API_KEY",
        )

        mock_module = MagicMock()
        mock_module.AsyncOpenAI = MagicMock()
        with patch.dict("sys.modules", {"openai": mock_module}):
            provider = OpenAIProvider(config)
            assert provider.model == "gpt-4o"

    def test_openai_provider_missing_key(self, monkeypatch):
        """API key가 없으면 LLMProviderError."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        config = LLMConfig(
            provider=LLMProviderEnum.OPENAI,
            api_key_env="OPENAI_API_KEY",
        )
        with pytest.raises(LLMProviderError, match="OPENAI_API_KEY"):
            OpenAIProvider(config)

    def test_ollama_provider_creation(self):
        """OllamaProvider는 API key 없이 생성 가능."""
        config = LLMConfig(
            provider=LLMProviderEnum.OLLAMA,
            model="llama3",
        )
        provider = OllamaProvider(config)
        assert provider.model == "llama3"
        assert provider._base_url == "http://localhost:11434"

    def test_ollama_provider_custom_url(self, monkeypatch):
        """OLLAMA_BASE_URL 환경변수로 URL 변경."""
        monkeypatch.setenv("OLLAMA_BASE_URL", "http://custom:1234")
        config = LLMConfig(provider=LLMProviderEnum.OLLAMA, model="llama3")
        provider = OllamaProvider(config)
        assert provider._base_url == "http://custom:1234"


# ──────────────────────────────────────────────
# Factory Tests
# ──────────────────────────────────────────────


class TestFactory:
    """LLMProviderFactory 테스트."""

    def test_factory_create_anthropic(self, monkeypatch):
        """Factory -> AnthropicProvider."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        config = LLMConfig(provider=LLMProviderEnum.ANTHROPIC)

        mock_module = MagicMock()
        mock_module.AsyncAnthropic = MagicMock()
        with patch.dict("sys.modules", {"anthropic": mock_module}):
            provider = LLMProviderFactory.create(config)
            assert isinstance(provider, AnthropicProvider)

    def test_factory_create_openai(self, monkeypatch):
        """Factory -> OpenAIProvider."""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        config = LLMConfig(
            provider=LLMProviderEnum.OPENAI,
            api_key_env="OPENAI_API_KEY",
        )

        mock_module = MagicMock()
        mock_module.AsyncOpenAI = MagicMock()
        with patch.dict("sys.modules", {"openai": mock_module}):
            provider = LLMProviderFactory.create(config)
            assert isinstance(provider, OpenAIProvider)

    def test_factory_create_ollama(self):
        """Factory -> OllamaProvider."""
        config = LLMConfig(
            provider=LLMProviderEnum.OLLAMA,
            model="llama3",
        )
        provider = LLMProviderFactory.create(config)
        assert isinstance(provider, OllamaProvider)

    def test_factory_invalid_provider(self):
        """잘못된 provider Enum 값이면 LLMProviderError."""
        config = LLMConfig()
        # provider를 직접 잘못된 값으로 설정
        config.provider = "invalid"  # type: ignore[assignment]
        with pytest.raises(LLMProviderError, match="지원하지 않는"):
            LLMProviderFactory.create(config)


# ──────────────────────────────────────────────
# create_llm_provider Tests
# ──────────────────────────────────────────────


class TestCreateLLMProvider:
    """create_llm_provider 편의 함수 테스트."""

    def test_simple_provider(self):
        """fallback 없으면 단일 Provider."""
        config = LLMConfig(
            provider=LLMProviderEnum.OLLAMA,
            model="llama3",
        )
        provider = create_llm_provider(config)
        assert isinstance(provider, OllamaProvider)

    def test_with_fallback(self):
        """fallback 있으면 FallbackLLMProvider."""
        config = LLMConfig(
            provider=LLMProviderEnum.OLLAMA,
            model="llama3",
            fallback=LLMConfig(
                provider=LLMProviderEnum.OLLAMA,
                model="llama3:7b",
            ),
        )
        provider = create_llm_provider(config)
        assert isinstance(provider, FallbackLLMProvider)


# ──────────────────────────────────────────────
# Fallback Provider Tests
# ──────────────────────────────────────────────


class TestFallbackProvider:
    """FallbackLLMProvider 테스트."""

    @pytest.fixture
    def primary(self) -> BaseLLMProvider:
        mock = AsyncMock(spec=BaseLLMProvider)
        mock.config = LLMConfig(provider=LLMProviderEnum.OLLAMA, model="primary")
        mock.get_usage.return_value = {"total_input_tokens": 100, "total_output_tokens": 50}
        return mock

    @pytest.fixture
    def fallback(self) -> BaseLLMProvider:
        mock = AsyncMock(spec=BaseLLMProvider)
        mock.config = LLMConfig(provider=LLMProviderEnum.OLLAMA, model="fallback")
        mock.get_usage.return_value = {"total_input_tokens": 20, "total_output_tokens": 10}
        return mock

    async def test_primary_success(self, primary, fallback):
        """Primary 성공 시 Fallback은 호출되지 않는다."""
        primary.generate = AsyncMock(
            return_value=LLMResponse(content="primary ok")
        )
        provider = FallbackLLMProvider(primary, fallback)
        result = await provider.generate("test")
        assert result.content == "primary ok"
        fallback.generate.assert_not_called()

    async def test_primary_failure_fallback(self, primary, fallback):
        """Primary 실패 시 Fallback으로 전환된다."""
        primary.generate = AsyncMock(side_effect=LLMConnectionError("fail"))
        fallback.generate = AsyncMock(
            return_value=LLMResponse(content="fallback ok")
        )
        provider = FallbackLLMProvider(primary, fallback)
        result = await provider.generate("test")
        assert result.content == "fallback ok"

    async def test_primary_tools_failure_fallback(self, primary, fallback):
        """Primary tool 호출 실패 시 Fallback으로 전환된다."""
        primary.generate_with_tools = AsyncMock(
            side_effect=LLMConnectionError("fail")
        )
        fallback.generate_with_tools = AsyncMock(
            return_value=LLMResponse(content="fallback tools ok")
        )
        tools = [ToolDefinition(name="t", description="d", parameters={})]
        provider = FallbackLLMProvider(primary, fallback)
        result = await provider.generate_with_tools("test", tools)
        assert result.content == "fallback tools ok"

    def test_combined_usage(self, primary, fallback):
        """Primary + Fallback 사용량이 합산된다."""
        provider = FallbackLLMProvider(primary, fallback)
        usage = provider.get_usage()
        assert usage["total_input_tokens"] == 120
        assert usage["total_output_tokens"] == 60


# ──────────────────────────────────────────────
# Usage Tracking Tests
# ──────────────────────────────────────────────


class TestUsageTracking:
    """토큰 사용량 추적 테스트."""

    def test_initial_usage_zero(self):
        """초기 사용량은 0."""
        config = LLMConfig(provider=LLMProviderEnum.OLLAMA, model="test")
        provider = OllamaProvider(config)
        usage = provider.get_usage()
        assert usage["total_input_tokens"] == 0
        assert usage["total_output_tokens"] == 0

    def test_track_usage(self):
        """_track_usage()로 토큰이 누적된다."""
        config = LLMConfig(provider=LLMProviderEnum.OLLAMA, model="test")
        provider = OllamaProvider(config)

        resp1 = LLMResponse(content="a", input_tokens=10, output_tokens=5)
        resp2 = LLMResponse(content="b", input_tokens=20, output_tokens=15)
        provider._track_usage(resp1)
        provider._track_usage(resp2)

        usage = provider.get_usage()
        assert usage["total_input_tokens"] == 30
        assert usage["total_output_tokens"] == 20


# ──────────────────────────────────────────────
# Error Classes Tests
# ──────────────────────────────────────────────


class TestErrors:
    """에러 클래스 테스트."""

    def test_error_hierarchy(self):
        """모든 에러가 LLMProviderError의 하위 클래스이다."""
        from matsci_builder.core.llm_provider import (
            LLMAuthenticationError,
            LLMConnectionError,
            LLMRateLimitError,
        )

        assert issubclass(LLMAuthenticationError, LLMProviderError)
        assert issubclass(LLMRateLimitError, LLMProviderError)
        assert issubclass(LLMConnectionError, LLMProviderError)

    def test_error_message(self):
        """에러 메시지가 올바르게 설정된다."""
        err = LLMProviderError("test error")
        assert str(err) == "test error"
