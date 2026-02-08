"""모든 Agent의 추상 기본 클래스.

모든 Agent는 이 클래스를 상속하여 execute()와 _register_tools()를 구현한다.
LLM 호출, 도구 등록, 역량 정보 제공을 표준화한다.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import structlog

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.llm_provider import BaseLLMProvider, LLMResponse, ToolDefinition

logger = structlog.get_logger()


class BaseAgent(ABC):
    """모든 Agent의 추상 기본 클래스.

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
        """액션을 받아 처리하고 결과를 반환한다.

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
        self._logger.info(
            "llm_call_start",
            prompt_length=len(prompt),
            use_tools=use_tools,
        )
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
        self._logger.debug("tool_registered", tool_name=tool.name)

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
