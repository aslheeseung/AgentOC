# [Design] core-agents — 핵심 에이전트

- **Feature**: F08 core-agents
- **Phase**: Design
- **Date**: 2026-02-08

---

## 1. planner.py — PlannerAgent

```python
class PlannerAgent(BaseAgent):
    name = "planner"
    description = "자연어 연구 계획을 DAG로 변환한다"
    category = "core"

    def _register_tools(self) -> None: ...
    async def execute(self, action: str, payload: dict) -> dict: ...
    async def create_dag(self, question: str, sub_questions: list[str] | None = None) -> dict: ...
    def _build_dag(self, question: str, sub_questions: list[str]) -> "nx.DiGraph": ...
    def _dag_to_dict(self, dag: "nx.DiGraph") -> dict: ...
```

---

## 2. router.py — RouterAgent

```python
class RouterAgent(BaseAgent):
    name = "router"
    description = "태스크를 적절한 Agent에 배정한다"
    category = "core"

    def _register_tools(self) -> None: ...
    async def execute(self, action: str, payload: dict) -> dict: ...
    async def route_task(self, task: str, available_agents: list[dict]) -> dict: ...
    def _find_best_agent(self, task: str, agents: list[dict]) -> str | None: ...
```

---

## 3. builder.py — BuilderAgent

```python
class BuilderAgent(BaseAgent):
    name = "builder"
    description = "런타임에 동적 Agent를 생성한다"
    category = "core"

    def _register_tools(self) -> None: ...
    async def execute(self, action: str, payload: dict) -> dict: ...
    async def build_agent(self, name: str, description: str,
                          tools: list[str] | None = None) -> dict: ...
```

---

## 4. pm_agent.py — ResearchPMAgent

```python
@dataclass
class Intent:
    type: str       # "new_research", "continue_research", "query", "command"
    question: str | None = None
    card_id: str | None = None
    query: str | None = None
    command: str | None = None

class ResearchPMAgent(BaseAgent):
    name = "pm"
    description = "연구 PDCA 사이클을 조율하는 프로젝트 매니저"
    category = "core"

    def __init__(self, llm, config, **kwargs) -> None:
        # PDCACycleEngine, HypothesisManager, DecisionEngine 생성
        # active_cards: dict[str, ResearchCard]
    def _register_tools(self) -> None: ...
    async def execute(self, action: str, payload: dict) -> dict: ...
    async def interpret(self, user_input: str) -> Intent: ...
    async def handle_new_question(self, question: str) -> dict: ...
    async def advance_phase(self, card_id: str) -> dict: ...
    def restore_cards(self, cards: list[ResearchCard]) -> None: ...
    def get_active_cards(self) -> list[ResearchCard]: ...
```

---

## 5. agents 패키지 구조

```
agents/
  __init__.py
  core/
    __init__.py        → PlannerAgent, RouterAgent, BuilderAgent, ResearchPMAgent
    planner.py
    router.py
    builder.py
    pm_agent.py
```

---

## 6. AGENT_CLASS_MAP 등록

core/registry.py의 AGENT_CLASS_MAP에 4개 Agent를 등록한다.

```python
# agents/core/__init__.py에서 import 후
AGENT_CLASS_MAP.update({
    "planner": PlannerAgent,
    "router": RouterAgent,
    "builder": BuilderAgent,
    "pm": ResearchPMAgent,
})
```

---

## 7. 테스트 설계

### test_planner.py (6 tests)
| Test | Description |
|------|-------------|
| test_agent_name | name="planner" |
| test_agent_category | category="core" |
| test_execute_create_dag | DAG 생성 action |
| test_create_dag_returns_dict | DAG dict 반환 |
| test_build_dag_nodes | DAG 노드 존재 |
| test_dag_to_dict | dict 변환 |

### test_router.py (6 tests)
| Test | Description |
|------|-------------|
| test_agent_name | name="router" |
| test_execute_route_task | 라우팅 action |
| test_find_best_agent_keyword | 키워드 매칭 |
| test_find_best_agent_not_found | 매칭 실패 |
| test_route_task_returns_dict | 결과 dict |
| test_agent_category | category="core" |

### test_builder.py (5 tests)
| Test | Description |
|------|-------------|
| test_agent_name | name="builder" |
| test_execute_build_agent | 빌드 action |
| test_build_agent_creates | Agent 생성 |
| test_build_agent_returns_dict | 결과 dict |
| test_agent_category | category="core" |

### test_pm_agent.py (8 tests)
| Test | Description |
|------|-------------|
| test_agent_name | name="pm" |
| test_has_pdca_engine | PDCACycleEngine 보유 |
| test_has_hypothesis_manager | HypothesisManager 보유 |
| test_has_decision_engine | DecisionEngine 보유 |
| test_interpret_new_research | 새 연구 Intent |
| test_handle_new_question | Research Card 생성 |
| test_advance_phase | 서브페이즈 전진 |
| test_restore_cards | Card 복원 |

---

## 8. 파일 크기 예상

| File | Lines |
|------|-------|
| planner.py | ~140 |
| router.py | ~130 |
| builder.py | ~100 |
| pm_agent.py | ~220 |
| test_planner.py | ~100 |
| test_router.py | ~100 |
| test_builder.py | ~80 |
| test_pm_agent.py | ~150 |
