# [Plan] core-agents — 핵심 에이전트

- **Feature**: F08 core-agents
- **Phase**: Plan
- **Date**: 2026-02-08
- **Dependencies**: F04 message-registry, F07 pdca-engine

---

## 1. 목표

4개 Core Agent(Planner, Router, Builder, PM Agent)를 구현한다.
모든 Agent는 BaseAgent(F02)를 상속하고 AgentRegistry에 등록된다.

## 2. 모듈 목록

| Module | Path | Description |
|--------|------|-------------|
| planner.py | `src/matsci_builder/agents/core/planner.py` | 자연어 → DAG 변환 |
| router.py | `src/matsci_builder/agents/core/router.py` | 태스크 → Agent 배정 |
| builder.py | `src/matsci_builder/agents/core/builder.py` | 동적 Agent 생성 |
| pm_agent.py | `src/matsci_builder/agents/core/pm_agent.py` | Research PM Agent (PDCA 조율) |

## 3. 기능 요구사항 (FR)

### planner.py
| FR | 설명 |
|----|------|
| FR-01 | PlannerAgent: BaseAgent 상속, name="planner" |
| FR-02 | execute("create_dag", payload): 연구 질문 → DAG 생성 |
| FR-03 | _build_dag(): NetworkX DiGraph 생성 |
| FR-04 | _register_tools(): create_dag 도구 등록 |

### router.py
| FR | 설명 |
|----|------|
| FR-05 | RouterAgent: BaseAgent 상속, name="router" |
| FR-06 | execute("route_task", payload): 태스크 → Agent 매칭 |
| FR-07 | _find_best_agent(): Agent capabilities 기반 매칭 |
| FR-08 | _register_tools(): route_task 도구 등록 |

### builder.py
| FR | 설명 |
|----|------|
| FR-09 | BuilderAgent: BaseAgent 상속, name="builder" |
| FR-10 | execute("build_agent", payload): 동적 Agent 생성 |
| FR-11 | _create_dynamic_agent(): 런타임 Agent 생성 |
| FR-12 | _register_tools(): build_agent 도구 등록 |

### pm_agent.py
| FR | 설명 |
|----|------|
| FR-13 | ResearchPMAgent: BaseAgent 상속, name="pm" |
| FR-14 | execute("interpret"/"advance_phase"/"new_question") |
| FR-15 | interpret(): 사용자 입력 해석 → Intent |
| FR-16 | handle_new_question(): Research Card 생성 + P1 시작 |
| FR-17 | advance_phase(): PDCA 서브페이즈 전진 |
| FR-18 | active_cards 관리 |
| FR-19 | PDCACycleEngine, HypothesisManager, DecisionEngine 통합 |
| FR-20 | _register_tools(): PM 도구 등록 |

## 4. 테스트 범위

- test_planner.py: DAG 생성 (6+)
- test_router.py: Agent 매칭 (6+)
- test_builder.py: 동적 생성 (5+)
- test_pm_agent.py: PDCA 조율 (8+)
