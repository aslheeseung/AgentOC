"""Planner Agent — 자연어 연구 계획을 DAG로 변환한다.

연구 질문을 하위 질문으로 분해하고 NetworkX DiGraph를 생성한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent

logger = structlog.get_logger()


class PlannerAgent(BaseAgent):
    """자연어 연구 계획을 DAG로 변환하는 Agent.

    P3(실험 설계) 단계에서 호출되어 연구 질문을 실행 가능한
    태스크 그래프(DAG)로 변환한다.
    """

    name: str = "planner"
    description: str = "자연어 연구 계획을 DAG로 변환한다"
    category: str = "core"

    def _register_tools(self) -> None:
        """Planner 도구를 등록한다."""

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "create_dag"
            payload: {"question": str, "sub_questions": list[str] | None}

        Returns:
            실행 결과 dict
        """
        if action == "create_dag":
            return await self.create_dag(
                question=payload.get("question", ""),
                sub_questions=payload.get("sub_questions"),
            )
        return {"error": f"Unknown action: {action}"}

    async def create_dag(
        self,
        question: str,
        sub_questions: list[str] | None = None,
    ) -> dict[str, Any]:
        """연구 질문을 DAG로 변환한다.

        Args:
            question: 메인 연구 질문
            sub_questions: 하위 질문 리스트 (없으면 기본 1개)

        Returns:
            DAG dict (nodes, edges)
        """
        if not sub_questions:
            sub_questions = [f"Sub-task for: {question}"]

        dag = self._build_dag(question, sub_questions)
        result = self._dag_to_dict(dag)

        self._logger.info(
            "dag_created",
            question=question[:50],
            nodes=len(result["nodes"]),
            edges=len(result["edges"]),
        )
        return result

    def _build_dag(
        self, question: str, sub_questions: list[str]
    ) -> Any:
        """NetworkX DiGraph를 생성한다.

        Args:
            question: 메인 질문
            sub_questions: 하위 질문 리스트

        Returns:
            nx.DiGraph
        """
        import networkx as nx

        dag = nx.DiGraph()

        # 루트 노드
        dag.add_node("root", label=question, type="question")

        # 하위 태스크 노드
        for i, sq in enumerate(sub_questions):
            node_id = f"task_{i}"
            dag.add_node(node_id, label=sq, type="task")
            dag.add_edge("root", node_id)

        # 결과 수집 노드
        dag.add_node("collect", label="결과 수집", type="collect")
        for i in range(len(sub_questions)):
            dag.add_edge(f"task_{i}", "collect")

        return dag

    def _dag_to_dict(self, dag: Any) -> dict[str, Any]:
        """DAG를 dict로 변환한다.

        Args:
            dag: nx.DiGraph

        Returns:
            {"nodes": [...], "edges": [...]}
        """
        nodes = []
        for node_id, data in dag.nodes(data=True):
            nodes.append({
                "id": node_id,
                "label": data.get("label", ""),
                "type": data.get("type", "task"),
            })

        edges = []
        for src, dst in dag.edges():
            edges.append({"source": src, "target": dst})

        return {"nodes": nodes, "edges": edges}
