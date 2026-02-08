# [Design] core-agent

- **Feature**: F02 core-agent
- **Date**: 2026-02-08
- **Author**: MatSci Team
- **Plan Reference**: [core-agent.plan.md](../../01-plan/features/core-agent.plan.md)

---

## 1. Design Overview

Core Agent 인프라는 2개 모듈로 구성된다:

```
core/
├── llm_provider.py   # LLM API 추상화 계층
└── base_agent.py     # 모든 Agent의 부모 클래스
```

**Dependency:**

```
config/schema.py (LLMConfig, LLMProvider, MatSciConfig)
       │
       ▼
llm_provider.py ──► base_agent.py
```

---

## 2. llm_provider.py -- LLM Provider Abstraction

### 2.1 Data Models

```python
"""core/llm_provider.py -- LLM 제공자 추상화 계층."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import structlog

from matsci_builder.config.schema import LLMConfig, LLMProvider as LLMProviderEnum

logger = structlog.get_logger()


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
```

### 2.2 BaseLLMProvider ABC

```python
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
```

### 2.3 AnthropicProvider

```python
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

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Claude API로 텍스트를 생성한다."""

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Claude API로 도구 사용 포함 텍스트를 생성한다."""
```

### 2.4 OpenAIProvider

```python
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

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """OpenAI API로 텍스트를 생성한다."""

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """OpenAI API로 도구 사용 포함 텍스트를 생성한다."""
```

### 2.5 OllamaProvider

```python
class OllamaProvider(BaseLLMProvider):
    """Ollama 로컬 LLM Provider.

    HTTP API를 직접 호출하여 로컬 LLM을 사용한다.
    """

    OLLAMA_BASE_URL = "http://localhost:11434"

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        self._base_url = os.environ.get("OLLAMA_BASE_URL", self.OLLAMA_BASE_URL)

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Ollama HTTP API로 텍스트를 생성한다."""

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Ollama에서는 tool use를 지원하지 않으므로 generate()로 위임한다."""
```

### 2.6 Error Classes

```python
class LLMProviderError(Exception):
    """LLM Provider 관련 에러 기본 클래스."""

class LLMAuthenticationError(LLMProviderError):
    """API 키 인증 실패."""

class LLMRateLimitError(LLMProviderError):
    """API Rate Limit 초과."""

class LLMConnectionError(LLMProviderError):
    """API 연결 실패."""
```

### 2.7 LLMProviderFactory

```python
class LLMProviderFactory:
    """LLMConfig에서 적절한 Provider를 생성하는 팩토리.

    fallback 체인을 지원한다.
    """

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
            raise LLMProviderError(
                f"지원하지 않는 LLM provider: {config.provider}"
            )
        return provider_cls(config)
```

### 2.8 FallbackLLMProvider

```python
class FallbackLLMProvider(BaseLLMProvider):
    """Primary + Fallback 체인을 관리하는 Provider.

    Primary 실패 시 자동으로 Fallback Provider로 전환한다.
    """

    def __init__(self, primary: BaseLLMProvider, fallback: BaseLLMProvider) -> None:
        super().__init__(primary.config)
        self._primary = primary
        self._fallback = fallback

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        """Primary로 시도, 실패 시 Fallback으로 재시도."""

    async def generate_with_tools(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        system: str | None = None,
    ) -> LLMResponse:
        """Primary로 시도, 실패 시 Fallback으로 재시도."""

    def get_usage(self) -> dict[str, int]:
        """Primary + Fallback 누적 사용량 합산."""
```

### 2.9 create_llm_provider 편의 함수

```python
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
```

---

## 3. base_agent.py -- BaseAgent ABC

### 3.1 Class Design

```python
"""core/base_agent.py -- 모든 Agent의 추상 기본 클래스."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import structlog

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.llm_provider import BaseLLMProvider, LLMResponse, ToolDefinition

logger = structlog.get_logger()


class BaseAgent(ABC):
    """모든 Agent의 추상 기본 클래스.

    모든 Agent는 이 클래스를 상속하여 execute()와 _register_tools()를 구현한다.
    LLM 호출, 도구 사용, 역량 정보 제공을 표준화한다.

    Attributes:
        name: Agent 이름 (예: "mlip_runner", "pm")
        description: Router가 참고하는 Agent 설명
        category: Agent 카테고리 ("core", "simulation", "ml" 등)
    """

    name: str = ""
    description: str = ""
    category: str = ""

    def __init__(
        self,
        llm: BaseLLMProvider,
        config: MatSciConfig,
        **kwargs: Any,
    ) -> None:
        """BaseAgent 초기화.

        Args:
            llm: LLM Provider 인스턴스
            config: 전체 설정
            **kwargs: 하위 클래스용 추가 인자
        """
        self.llm = llm
        self.config = config
        self._tools: dict[str, ToolDefinition] = {}
        self._logger = logger.bind(agent=self.name, category=self.category)
        self._register_tools()

    @abstractmethod
    def _register_tools(self) -> None:
        """Agent별 도구를 등록한다.

        각 Agent는 이 메서드를 구현하여 자신의 도구를 self._tools에 등록한다.
        """

    @abstractmethod
    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """메시지를 받아 처리하고 결과를 반환한다.

        Args:
            action: 요청 행동 (예: "run_md", "evaluate_model")
            payload: 행동 파라미터

        Returns:
            실행 결과 dict
        """

    async def call_llm(
        self,
        prompt: str,
        system: str | None = None,
        use_tools: bool = False,
    ) -> LLMResponse:
        """LLM을 호출한다.

        Args:
            prompt: 사용자 프롬프트
            system: 시스템 프롬프트 (선택)
            use_tools: True이면 등록된 도구를 LLM에 전달

        Returns:
            LLMResponse
        """
        self._logger.info("llm_call_start", prompt_length=len(prompt), use_tools=use_tools)
        if use_tools and self._tools:
            response = await self.llm.generate_with_tools(
                prompt=prompt,
                tools=list(self._tools.values()),
                system=system,
            )
        else:
            response = await self.llm.generate(prompt=prompt, system=system)
        self._logger.info(
            "llm_call_end",
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
        )
        return response

    def register_tool(self, tool: ToolDefinition) -> None:
        """도구를 등록한다.

        Args:
            tool: 등록할 도구 정의
        """
        self._tools[tool.name] = tool

    def get_capabilities(self) -> dict[str, Any]:
        """Router가 참고할 Agent 역량 정보를 반환한다.

        Returns:
            Agent 역량 정보 dict
        """
        return {
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "tools": list(self._tools.keys()),
        }
```

---

## 4. `__init__.py` -- Public API

```python
"""core/ 패키지 공개 API."""

from .base_agent import BaseAgent
from .llm_provider import (
    AnthropicProvider,
    BaseLLMProvider,
    FallbackLLMProvider,
    LLMConnectionError,
    LLMProviderError,
    LLMProviderFactory,
    LLMRateLimitError,
    LLMAuthenticationError,
    LLMResponse,
    OllamaProvider,
    OpenAIProvider,
    ToolCall,
    ToolDefinition,
    create_llm_provider,
)

__all__ = [
    # Base Agent
    "BaseAgent",
    # LLM Provider
    "BaseLLMProvider",
    "AnthropicProvider",
    "OpenAIProvider",
    "OllamaProvider",
    "FallbackLLMProvider",
    "LLMProviderFactory",
    "create_llm_provider",
    # Data Models
    "LLMResponse",
    "ToolDefinition",
    "ToolCall",
    # Errors
    "LLMProviderError",
    "LLMAuthenticationError",
    "LLMRateLimitError",
    "LLMConnectionError",
]
```

---

## 5. Test Design

### 5.1 test_base_agent.py

| Test | Description |
|------|-------------|
| `test_concrete_agent_creation` | BaseAgent 구체 서브클래스 생성 |
| `test_agent_name_and_category` | name, description, category 설정 |
| `test_register_tool` | register_tool()로 도구 등록 |
| `test_get_capabilities` | get_capabilities() 반환 형식 |
| `test_get_capabilities_with_tools` | 도구 등록 후 capabilities에 포함 |
| `test_call_llm_without_tools` | use_tools=False일 때 generate() 호출 |
| `test_call_llm_with_tools` | use_tools=True일 때 generate_with_tools() 호출 |
| `test_execute_abstract` | BaseAgent 직접 인스턴스화 불가 (TypeError) |

### 5.2 test_llm_provider.py

| Test | Description |
|------|-------------|
| `test_anthropic_provider_creation` | AnthropicProvider 생성 (API key 있음) |
| `test_anthropic_provider_missing_key` | API key 없으면 LLMProviderError |
| `test_openai_provider_creation` | OpenAIProvider 생성 |
| `test_openai_provider_missing_key` | API key 없으면 LLMProviderError |
| `test_ollama_provider_creation` | OllamaProvider 생성 (key 불필요) |
| `test_factory_create_anthropic` | Factory -> AnthropicProvider |
| `test_factory_create_openai` | Factory -> OpenAIProvider |
| `test_factory_create_ollama` | Factory -> OllamaProvider |
| `test_factory_invalid_provider` | 잘못된 provider -> LLMProviderError |
| `test_create_llm_provider_simple` | create_llm_provider() 단일 provider |
| `test_create_llm_provider_with_fallback` | create_llm_provider() fallback 체인 |
| `test_fallback_provider_primary_success` | Primary 성공 시 fallback 호출 안함 |
| `test_fallback_provider_primary_failure` | Primary 실패 시 fallback으로 전환 |
| `test_usage_tracking` | get_usage() 토큰 누적 추적 |
| `test_llm_response_dataclass` | LLMResponse 필드 확인 |
| `test_tool_definition_dataclass` | ToolDefinition 필드 확인 |
| `test_tool_call_dataclass` | ToolCall 필드 확인 |

---

## 6. Error Handling Strategy

| Situation | Error | Handling |
|-----------|-------|----------|
| API key missing | `LLMProviderError` | Provider 생성 시 즉시 발생 |
| API rate limit | `LLMRateLimitError` | FallbackProvider가 대체 호출 |
| API connection fail | `LLMConnectionError` | FallbackProvider가 대체 호출 |
| Invalid provider type | `LLMProviderError` | Factory에서 발생 |
| Ollama not running | `LLMConnectionError` | 로그 경고 + 에러 반환 |

---

## 7. Implementation Checklist

### llm_provider.py (FR-07 ~ FR-13)
- [ ] `ToolDefinition` dataclass
- [ ] `ToolCall` dataclass
- [ ] `LLMResponse` dataclass
- [ ] `LLMProviderError`, `LLMAuthenticationError`, `LLMRateLimitError`, `LLMConnectionError`
- [ ] `BaseLLMProvider` ABC (generate, generate_with_tools, get_usage, _track_usage)
- [ ] `AnthropicProvider` (anthropic SDK)
- [ ] `OpenAIProvider` (openai SDK)
- [ ] `OllamaProvider` (HTTP API)
- [ ] `FallbackLLMProvider` (primary + fallback)
- [ ] `LLMProviderFactory.create()`
- [ ] `create_llm_provider()` 편의 함수

### base_agent.py (FR-01 ~ FR-06)
- [ ] `BaseAgent` ABC
- [ ] `__init__()` with DI
- [ ] `_register_tools()` abstract
- [ ] `execute()` abstract
- [ ] `call_llm()` concrete
- [ ] `register_tool()` concrete
- [ ] `get_capabilities()` concrete

### __init__.py
- [ ] All public classes import + `__all__`

### tests/
- [ ] `test_base_agent.py` -- 8 tests
- [ ] `test_llm_provider.py` -- 17 tests

---

## 8. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-08 | Initial design |
