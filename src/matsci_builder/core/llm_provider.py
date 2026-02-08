"""LLM 제공자 추상화 계층.

Anthropic Claude, OpenAI GPT, Ollama 로컬 LLM을 통일된 인터페이스로 제공한다.
Fallback 체인과 토큰 사용량 추적을 지원한다.
"""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import structlog

from matsci_builder.config.schema import LLMConfig, LLMProvider as LLMProviderEnum

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────


@dataclass
class ToolDefinition:
    """LLM에 전달할 도구 정의."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass
class ToolCall:
    """LLM이 요청한 도구 호출."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    """LLM 응답 결과."""

    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    stop_reason: str | None = None


# ──────────────────────────────────────────────
# Errors
# ──────────────────────────────────────────────


class LLMProviderError(Exception):
    """LLM Provider 관련 에러 기본 클래스."""


class LLMAuthenticationError(LLMProviderError):
    """API 키 인증 실패."""


class LLMRateLimitError(LLMProviderError):
    """API Rate Limit 초과."""


class LLMConnectionError(LLMProviderError):
    """API 연결 실패."""


# ──────────────────────────────────────────────
# Base Provider
# ──────────────────────────────────────────────


class BaseLLMProvider(ABC):
    """LLM 제공자 추상 기본 클래스.

    모든 LLM Provider는 이 클래스를 상속하여
    generate()와 generate_with_tools()를 구현한다.
    """

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.model = config.model
        self.temperature = config.temperature
        self.max_tokens = config.max_tokens
        self._total_input_tokens: int = 0
        self._total_output_tokens: int = 0

    @abstractmethod
    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """프롬프트로 텍스트를 생성한다.

        Args:
            prompt: 사용자 프롬프트
            system: 시스템 프롬프트 (선택)

        Returns:
            LLMResponse
        """

    @abstractmethod
    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """도구 정의와 함께 텍스트를 생성한다.

        Args:
            prompt: 사용자 프롬프트
            tools: 사용 가능한 도구 목록
            system: 시스템 프롬프트 (선택)

        Returns:
            LLMResponse (tool_calls 포함 가능)
        """

    def get_usage(self) -> dict[str, int]:
        """누적 토큰 사용량을 반환한다."""
        return {
            "total_input_tokens": self._total_input_tokens,
            "total_output_tokens": self._total_output_tokens,
        }

    def _track_usage(self, response: LLMResponse) -> None:
        """토큰 사용량을 누적 추적한다."""
        self._total_input_tokens += response.input_tokens
        self._total_output_tokens += response.output_tokens


# ──────────────────────────────────────────────
# Anthropic Provider
# ──────────────────────────────────────────────


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude API Provider."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        api_key = os.environ.get(config.api_key_env)
        if not api_key:
            raise LLMProviderError(
                f"환경변수 '{config.api_key_env}'가 설정되지 않았습니다."
            )
        import anthropic

        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._logger = logger.bind(provider="anthropic", model=self.model)

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Claude API로 텍스트를 생성한다."""
        try:
            kwargs: dict[str, Any] = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system:
                kwargs["system"] = system
            if self.temperature > 0:
                kwargs["temperature"] = self.temperature

            response = await self._client.messages.create(**kwargs)

            content = ""
            for block in response.content:
                if block.type == "text":
                    content += block.text

            result = LLMResponse(
                content=content,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                model=response.model,
                stop_reason=response.stop_reason,
            )
            self._track_usage(result)
            return result

        except Exception as e:
            self._logger.error("anthropic_generate_error", error=str(e))
            raise LLMConnectionError(f"Anthropic API 호출 실패: {e}") from e

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Claude API로 도구 사용 포함 텍스트를 생성한다."""
        try:
            anthropic_tools = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.parameters,
                }
                for t in tools
            ]

            kwargs: dict[str, Any] = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "tools": anthropic_tools,
            }
            if system:
                kwargs["system"] = system
            if self.temperature > 0:
                kwargs["temperature"] = self.temperature

            response = await self._client.messages.create(**kwargs)

            content = ""
            tool_calls: list[ToolCall] = []
            for block in response.content:
                if block.type == "text":
                    content += block.text
                elif block.type == "tool_use":
                    tool_calls.append(
                        ToolCall(id=block.id, name=block.name, arguments=block.input)
                    )

            result = LLMResponse(
                content=content,
                tool_calls=tool_calls,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                model=response.model,
                stop_reason=response.stop_reason,
            )
            self._track_usage(result)
            return result

        except Exception as e:
            self._logger.error("anthropic_tool_error", error=str(e))
            raise LLMConnectionError(f"Anthropic API 호출 실패: {e}") from e


# ──────────────────────────────────────────────
# OpenAI Provider
# ──────────────────────────────────────────────


class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT API Provider."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        api_key = os.environ.get(config.api_key_env)
        if not api_key:
            raise LLMProviderError(
                f"환경변수 '{config.api_key_env}'가 설정되지 않았습니다."
            )
        import openai

        self._client = openai.AsyncOpenAI(api_key=api_key)
        self._logger = logger.bind(provider="openai", model=self.model)

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """OpenAI API로 텍스트를 생성한다."""
        try:
            messages: list[dict[str, str]] = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = await self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
            )

            choice = response.choices[0]
            result = LLMResponse(
                content=choice.message.content or "",
                input_tokens=response.usage.prompt_tokens if response.usage else 0,
                output_tokens=response.usage.completion_tokens if response.usage else 0,
                model=response.model,
                stop_reason=choice.finish_reason,
            )
            self._track_usage(result)
            return result

        except Exception as e:
            self._logger.error("openai_generate_error", error=str(e))
            raise LLMConnectionError(f"OpenAI API 호출 실패: {e}") from e

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """OpenAI API로 도구 사용 포함 텍스트를 생성한다."""
        try:
            messages: list[dict[str, str]] = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            openai_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]

            response = await self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                tools=openai_tools,
            )

            choice = response.choices[0]
            content = choice.message.content or ""
            tool_calls: list[ToolCall] = []
            if choice.message.tool_calls:
                for tc in choice.message.tool_calls:
                    tool_calls.append(
                        ToolCall(
                            id=tc.id,
                            name=tc.function.name,
                            arguments=json.loads(tc.function.arguments),
                        )
                    )

            result = LLMResponse(
                content=content,
                tool_calls=tool_calls,
                input_tokens=response.usage.prompt_tokens if response.usage else 0,
                output_tokens=response.usage.completion_tokens if response.usage else 0,
                model=response.model,
                stop_reason=choice.finish_reason,
            )
            self._track_usage(result)
            return result

        except Exception as e:
            self._logger.error("openai_tool_error", error=str(e))
            raise LLMConnectionError(f"OpenAI API 호출 실패: {e}") from e


# ──────────────────────────────────────────────
# Ollama Provider
# ──────────────────────────────────────────────


class OllamaProvider(BaseLLMProvider):
    """Ollama 로컬 LLM Provider.

    HTTP API를 직접 호출하여 로컬 LLM을 사용한다.
    """

    OLLAMA_BASE_URL = "http://localhost:11434"

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        self._base_url = os.environ.get("OLLAMA_BASE_URL", self.OLLAMA_BASE_URL)
        self._logger = logger.bind(provider="ollama", model=self.model)

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Ollama HTTP API로 텍스트를 생성한다."""
        import aiohttp

        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if system:
            payload["system"] = system

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._base_url}/api/generate",
                    json=payload,
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        raise LLMConnectionError(
                            f"Ollama API 오류 (status={resp.status}): {text[:200]}"
                        )
                    data = await resp.json()

            result = LLMResponse(
                content=data.get("response", ""),
                input_tokens=data.get("prompt_eval_count", 0),
                output_tokens=data.get("eval_count", 0),
                model=data.get("model", self.model),
            )
            self._track_usage(result)
            return result

        except LLMConnectionError:
            raise
        except Exception as e:
            self._logger.error("ollama_generate_error", error=str(e))
            raise LLMConnectionError(f"Ollama 연결 실패: {e}") from e

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Ollama는 tool use 미지원. 도구 설명을 프롬프트에 포함하여 generate()로 위임."""
        tools_desc = "\n".join(
            f"- {t.name}: {t.description}" for t in tools
        )
        augmented = (
            f"Available tools:\n{tools_desc}\n\n"
            f"If you need to use a tool, respond with JSON: "
            f'{{"tool": "name", "arguments": {{...}}}}\n\n{prompt}'
        )
        return await self.generate(augmented, system=system)


# ──────────────────────────────────────────────
# Fallback Provider
# ──────────────────────────────────────────────


class FallbackLLMProvider(BaseLLMProvider):
    """Primary + Fallback 체인을 관리하는 Provider.

    Primary 실패 시 자동으로 Fallback Provider로 전환한다.
    """

    def __init__(self, primary: BaseLLMProvider, fallback: BaseLLMProvider) -> None:
        super().__init__(primary.config)
        self._primary = primary
        self._fallback = fallback
        self._logger = logger.bind(provider="fallback")

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Primary로 시도, 실패 시 Fallback으로 재시도."""
        try:
            return await self._primary.generate(prompt, system)
        except LLMProviderError as e:
            self._logger.warning("primary_failed_fallback", error=str(e))
            return await self._fallback.generate(prompt, system)

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Primary로 시도, 실패 시 Fallback으로 재시도."""
        try:
            return await self._primary.generate_with_tools(prompt, tools, system)
        except LLMProviderError as e:
            self._logger.warning("primary_tools_failed_fallback", error=str(e))
            return await self._fallback.generate_with_tools(prompt, tools, system)

    def get_usage(self) -> dict[str, int]:
        """Primary + Fallback 누적 사용량 합산."""
        p = self._primary.get_usage()
        f = self._fallback.get_usage()
        return {
            "total_input_tokens": p["total_input_tokens"] + f["total_input_tokens"],
            "total_output_tokens": p["total_output_tokens"] + f["total_output_tokens"],
        }


# ──────────────────────────────────────────────
# Factory
# ──────────────────────────────────────────────


class LLMProviderFactory:
    """LLMConfig에서 적절한 Provider를 생성하는 팩토리."""

    _PROVIDERS: dict[LLMProviderEnum, type[BaseLLMProvider]] = {
        LLMProviderEnum.ANTHROPIC: AnthropicProvider,
        LLMProviderEnum.OPENAI: OpenAIProvider,
        LLMProviderEnum.OLLAMA: OllamaProvider,
    }

    @classmethod
    def create(cls, config: LLMConfig) -> BaseLLMProvider:
        """LLMConfig에 따라 Provider를 생성한다.

        Args:
            config: LLM 설정

        Returns:
            BaseLLMProvider 인스턴스

        Raises:
            LLMProviderError: 지원하지 않는 provider
        """
        provider_cls = cls._PROVIDERS.get(config.provider)
        if provider_cls is None:
            raise LLMProviderError(f"지원하지 않는 LLM provider: {config.provider}")
        return provider_cls(config)


def create_llm_provider(config: LLMConfig) -> BaseLLMProvider:
    """LLMConfig에서 Provider를 생성한다.

    fallback이 설정되어 있으면 FallbackLLMProvider를 반환한다.

    Args:
        config: LLM 설정

    Returns:
        BaseLLMProvider (단일 또는 Fallback 래퍼)
    """
    primary = LLMProviderFactory.create(config)
    if config.fallback:
        fallback = LLMProviderFactory.create(config.fallback)
        return FallbackLLMProvider(primary, fallback)
    return primary
