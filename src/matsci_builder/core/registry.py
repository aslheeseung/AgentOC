"""Agent 중앙 레지스트리.

Config를 읽어 해당하는 Agent만 인스턴스화한다.
런타임에 Builder Agent가 새 Agent를 추가할 수도 있다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.config.schema import MatSciConfig
from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import BaseLLMProvider

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Errors
# ──────────────────────────────────────────────


class RegistryError(Exception):
    """레지스트리 에러 기본 클래스."""


class AgentNotFoundError(RegistryError):
    """Agent를 찾을 수 없음."""


# ──────────────────────────────────────────────
# Agent Class Map
# ──────────────────────────────────────────────

# Agent 이름 → 클래스 매핑. F08~F11에서 Agent 구현 시 등록.
AGENT_CLASS_MAP: dict[str, type[BaseAgent]] = {}


# ──────────────────────────────────────────────
# AgentRegistry
# ──────────────────────────────────────────────


class AgentRegistry:
    """Config 기반 Agent 중앙 레지스트리.

    Config의 agents 섹션에 명시된 Agent만 빌드한다.
    런타임에도 새 Agent를 등록할 수 있다.
    """

    def __init__(self, config: MatSciConfig) -> None:
        """AgentRegistry를 초기화한다.

        Args:
            config: 전체 설정
        """
        self.config = config
        self._agents: dict[str, BaseAgent] = {}
        self._logger = logger.bind(component="agent_registry")

    def build_all(
        self,
        llm: BaseLLMProvider,
        memory: Any = None,
    ) -> None:
        """Config의 agents 섹션 기반으로 전체 Agent를 빌드한다.

        Args:
            llm: LLM Provider 인스턴스
            memory: MemoryStore 인스턴스 (F05에서 구현)
        """
        categories = ["core", "data", "simulation", "ml", "analysis", "experiment", "output"]
        for category in categories:
            agent_names = getattr(self.config.agents, category, [])
            for name in agent_names:
                if name not in AGENT_CLASS_MAP:
                    self._logger.debug(
                        "agent_class_not_found",
                        agent_name=name,
                        category=category,
                    )
                    continue
                try:
                    cls = AGENT_CLASS_MAP[name]
                    agent = cls(llm=llm, config=self.config)
                    self._agents[name] = agent
                    self._logger.info(
                        "agent_built",
                        agent_name=name,
                        category=category,
                    )
                except Exception as e:
                    self._logger.warning(
                        "agent_build_failed",
                        agent_name=name,
                        error=str(e),
                    )

    def register(self, name: str, agent: BaseAgent) -> None:
        """런타임에 Agent를 등록한다.

        Args:
            name: Agent 이름
            agent: BaseAgent 인스턴스
        """
        self._agents[name] = agent
        self._logger.info("agent_registered", agent_name=name)

    def get(self, name: str) -> BaseAgent:
        """Agent를 조회한다.

        Args:
            name: Agent 이름

        Returns:
            BaseAgent 인스턴스

        Raises:
            AgentNotFoundError: Agent가 없을 때
        """
        if name not in self._agents:
            raise AgentNotFoundError(f"Agent를 찾을 수 없습니다: {name}")
        return self._agents[name]

    def has(self, name: str) -> bool:
        """Agent 존재 여부를 확인한다.

        Args:
            name: Agent 이름

        Returns:
            존재하면 True
        """
        return name in self._agents

    def list_available(self) -> list[dict[str, Any]]:
        """전체 Agent capabilities 목록을 반환한다.

        Returns:
            각 Agent의 get_capabilities() 결과 리스트
        """
        return [agent.get_capabilities() for agent in self._agents.values()]

    def list_names(self) -> list[str]:
        """등록된 Agent 이름 목록을 반환한다.

        Returns:
            Agent 이름 리스트
        """
        return list(self._agents.keys())
