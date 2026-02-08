"""Router Agent — 태스크를 적절한 Agent에 배정한다.

D2(DAG 실행) 단계에서 각 태스크 노드를 어떤 Agent가 처리할지 결정한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent

logger = structlog.get_logger()

# 키워드 → Agent 매핑 (기본 휴리스틱)
_KEYWORD_MAP: dict[str, list[str]] = {
    "mlip_runner": ["mlip", "md", "molecular dynamics", "simulation", "mace", "chgnet"],
    "dft_runner": ["dft", "vasp", "quantum espresso", "ab initio"],
    "structure_builder": ["structure", "supercell", "defect", "doping", "slab"],
    "literature": ["paper", "literature", "search", "arxiv", "citation"],
    "data_scout": ["materials project", "aflow", "database", "mp"],
    "dataset_builder": ["dataset", "data", "feature", "descriptor"],
    "training": ["train", "model", "neural network", "gnn", "pytorch"],
    "hpo": ["hyperparameter", "optuna", "tuning", "optimization"],
    "evaluation": ["evaluate", "benchmark", "matbench", "metric"],
    "property_analyzer": ["property", "rdf", "msd", "analysis", "phonon"],
    "validator": ["validate", "physical", "sanity", "check"],
}


class RouterAgent(BaseAgent):
    """태스크를 적절한 Agent에 배정하는 Agent.

    Agent capabilities와 키워드 매칭을 기반으로 최적 Agent를 선택한다.
    """

    name: str = "router"
    description: str = "태스크를 적절한 Agent에 배정한다"
    category: str = "core"

    def _register_tools(self) -> None:
        """Router 도구를 등록한다."""

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "route_task"
            payload: {"task": str, "available_agents": list[dict]}

        Returns:
            실행 결과 dict
        """
        if action == "route_task":
            return await self.route_task(
                task=payload.get("task", ""),
                available_agents=payload.get("available_agents", []),
            )
        return {"error": f"Unknown action: {action}"}

    async def route_task(
        self,
        task: str,
        available_agents: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """태스크를 Agent에 매칭한다.

        Args:
            task: 태스크 설명
            available_agents: Agent capabilities 리스트

        Returns:
            {"agent": str | None, "task": str, "confidence": float}
        """
        agent_name = self._find_best_agent(task, available_agents)

        confidence = 0.8 if agent_name else 0.0
        self._logger.info(
            "task_routed",
            task=task[:50],
            agent=agent_name,
            confidence=confidence,
        )

        return {
            "agent": agent_name,
            "task": task,
            "confidence": confidence,
        }

    def _find_best_agent(
        self, task: str, agents: list[dict[str, Any]]
    ) -> str | None:
        """키워드 매칭으로 최적 Agent를 찾는다.

        Args:
            task: 태스크 설명
            agents: Agent capabilities 리스트

        Returns:
            Agent 이름 또는 None
        """
        task_lower = task.lower()
        agent_names = {a["name"] for a in agents}

        best_agent: str | None = None
        best_score = 0

        for agent_name, keywords in _KEYWORD_MAP.items():
            if agent_name not in agent_names:
                continue
            score = sum(1 for kw in keywords if kw in task_lower)
            if score > best_score:
                best_score = score
                best_agent = agent_name

        return best_agent
