"""agents/core/planner.py 테스트."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from matsci_builder.agents.core.planner import PlannerAgent


def _make_planner() -> PlannerAgent:
    """테스트용 PlannerAgent."""
    llm = MagicMock()
    config = MagicMock()
    return PlannerAgent(llm=llm, config=config)


class TestPlannerAgent:
    """PlannerAgent 테스트."""

    def test_agent_name(self):
        """name='planner'."""
        agent = _make_planner()
        assert agent.name == "planner"

    def test_agent_category(self):
        """category='core'."""
        agent = _make_planner()
        assert agent.category == "core"

    async def test_execute_create_dag(self):
        """create_dag action 실행."""
        agent = _make_planner()
        result = await agent.execute(
            "create_dag",
            {"question": "Si thermal conductivity", "sub_questions": ["Run MD", "Analyze"]},
        )
        assert "nodes" in result
        assert "edges" in result

    async def test_create_dag_returns_dict(self):
        """DAG dict 반환."""
        agent = _make_planner()
        result = await agent.create_dag("Test question", ["Task A", "Task B"])
        assert isinstance(result, dict)
        assert len(result["nodes"]) > 0

    async def test_build_dag_nodes(self):
        """DAG 노드 존재."""
        agent = _make_planner()
        result = await agent.create_dag(
            "Main question", ["Sub 1", "Sub 2", "Sub 3"]
        )
        # root + 3 tasks + collect = 5 nodes
        assert len(result["nodes"]) == 5

    async def test_dag_to_dict(self):
        """dict 변환."""
        agent = _make_planner()
        import networkx as nx

        dag = nx.DiGraph()
        dag.add_node("a", label="A", type="task")
        dag.add_node("b", label="B", type="task")
        dag.add_edge("a", "b")

        result = agent._dag_to_dict(dag)
        assert len(result["nodes"]) == 2
        assert len(result["edges"]) == 1
