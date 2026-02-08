"""Builder Agent — 런타임에 동적 Agent를 생성한다.

필요에 따라 새 Agent를 생성하고 AgentRegistry에 등록한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent

logger = structlog.get_logger()


class _DynamicAgent(BaseAgent):
    """런타임에 생성되는 동적 Agent."""

    name: str = "dynamic"
    description: str = ""
    category: str = "dynamic"

    def _register_tools(self) -> None:
        """동적 Agent는 도구를 등록하지 않는다."""

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """기본 실행: LLM에 질문을 전달한다.

        Args:
            action: 액션 이름
            payload: 파라미터

        Returns:
            LLM 응답 dict
        """
        prompt = payload.get("prompt", payload.get("question", str(payload)))
        response = await self.call_llm(prompt)
        return {"content": response.content, "action": action}


class BuilderAgent(BaseAgent):
    """런타임에 동적 Agent를 생성하는 Agent.

    연구 과정에서 필요한 커스텀 Agent를 생성하고
    AgentRegistry에 등록한다.
    """

    name: str = "builder"
    description: str = "런타임에 동적 Agent를 생성한다"
    category: str = "core"

    def _register_tools(self) -> None:
        """Builder 도구를 등록한다."""

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "build_agent"
            payload: {"name": str, "description": str, "tools": list | None}

        Returns:
            실행 결과 dict
        """
        if action == "build_agent":
            return await self.build_agent(
                name=payload.get("name", "unnamed"),
                description=payload.get("description", ""),
                tools=payload.get("tools"),
            )
        return {"error": f"Unknown action: {action}"}

    async def build_agent(
        self,
        name: str,
        description: str,
        tools: list[str] | None = None,
    ) -> dict[str, Any]:
        """동적 Agent를 생성한다.

        Args:
            name: Agent 이름
            description: Agent 설명
            tools: 사용할 도구 이름 리스트

        Returns:
            생성 결과 dict
        """
        agent = _DynamicAgent(llm=self.llm, config=self.config)
        agent.name = name
        agent.description = description

        self._logger.info(
            "dynamic_agent_created",
            agent_name=name,
            description=description[:50],
        )

        return {
            "name": name,
            "description": description,
            "created": True,
            "agent": agent,
        }
