# [Report] core-agents -- PDCA Completion Report

- **Feature**: F08 core-agents
- **Date**: 2026-02-08
- **PDCA Cycle**: 1
- **Final Match Rate**: 100% (61/61)
- **Status**: COMPLETED

---

## 1. Executive Summary

F08 core-agents는 **4개 핵심 Agent** (Planner, Router, Builder, PM Agent)를 구현했다.

- **총 구현 파일**: 소스 4개 + __init__.py 2개 + 테스트 4개 = 10개 파일
- **총 테스트**: 28개 전체 통과
- **Gap Analysis**: 100% Match Rate (PASS)
- **기존 테스트 회귀 없음**: 전체 239 passed

---

## 2. Deliverables

| File | Path | Description |
|------|------|-------------|
| planner.py | `src/matsci_builder/agents/core/planner.py` | PlannerAgent (NL→DAG) |
| router.py | `src/matsci_builder/agents/core/router.py` | RouterAgent (키워드 매칭) |
| builder.py | `src/matsci_builder/agents/core/builder.py` | BuilderAgent (동적 생성) |
| pm_agent.py | `src/matsci_builder/agents/core/pm_agent.py` | ResearchPMAgent (PDCA 조율) |
| test_planner.py | `tests/test_agents/test_core/test_planner.py` | 6 tests |
| test_router.py | `tests/test_agents/test_core/test_router.py` | 6 tests |
| test_builder.py | `tests/test_agents/test_core/test_builder.py` | 5 tests |
| test_pm_agent.py | `tests/test_agents/test_core/test_pm_agent.py` | 11 tests |

---

## 3. Key Design Choices

| Decision | Choice | Rationale |
|----------|--------|-----------|
| PlannerAgent DAG | NetworkX DiGraph | 의존성 그래프 표현에 최적 |
| RouterAgent 매칭 | 키워드 기반 휴리스틱 | LLM 없이도 빠르게 동작 |
| BuilderAgent | _DynamicAgent 내부 클래스 | 최소 기능, 추후 확장 |
| PMAgent | PDCACycleEngine/HypothesisManager/DecisionEngine 통합 | 단일 책임 유지 |
| AGENT_CLASS_MAP | agents/core/__init__.py에서 등록 | import 시 자동 등록 |

---

## 4. Architecture

```
ResearchPMAgent (pm)
    ├── PDCACycleEngine  → 상태 전이
    ├── HypothesisManager → 가설 관리
    ├── DecisionEngine   → 의사결정
    └── active_cards     → Research Card 관리

PlannerAgent → NetworkX DAG 생성
RouterAgent  → 태스크-Agent 매칭
BuilderAgent → 동적 Agent 생성
```

---

## 5. Next Steps

F08 완료. Phase 2 Core Agents (F07~F08) 전체 완료!

ROADMAP 기준 다음:
- **Phase 3: Domain Agents**
  - F09: data-agents (literature.py, data_scout.py, local_data.py)
  - F10: simulation-agents (mlip_runner.py, structure.py, dft_runner.py)
  - F11: ml-agents (dataset.py, training.py, evaluation.py, hpo.py, active_learn.py, generative.py)
