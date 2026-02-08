# [Plan] pdca-engine — PDCA 사이클 엔진

- **Feature**: F07 pdca-engine
- **Phase**: Plan
- **Date**: 2026-02-08
- **Dependencies**: F05 memory-system

---

## 1. 목표

PDCA 사이클 상태 머신, 가설 라이프사이클 관리, 의사결정 엔진을 구현한다.

## 2. 모듈 목록

| Module | Path | Description |
|--------|------|-------------|
| cycle.py | `src/matsci_builder/pdca/cycle.py` | PDCACycleEngine 상태 머신 |
| hypothesis.py | `src/matsci_builder/pdca/hypothesis.py` | HypothesisManager 가설 라이프사이클 |
| decision.py | `src/matsci_builder/pdca/decision.py` | DecisionEngine 의사결정 |

## 3. 기능 요구사항 (FR)

### cycle.py
| FR | 설명 |
|----|------|
| FR-01 | PDCAPhase enum (plan/do/check/act) |
| FR-02 | PDCASubPhase enum (P1~A4, 16단계) |
| FR-03 | TRANSITIONS dict (16개 전이 규칙) |
| FR-04 | PDCACycleEngine.advance(): 다음 서브페이즈 전진 |
| FR-05 | PDCACycleEngine.needs_human(): 사람 확인 필요 여부 |
| FR-06 | PDCACycleEngine.can_auto_advance(): 자동 진행 가능 여부 |
| FR-07 | PDCACycleEngine.should_terminate(): 종료 조건 판단 |
| FR-08 | MaxIterationsExceeded 예외 |
| FR-09 | _sub_to_phase(), _sub_to_action() 헬퍼 |

### hypothesis.py
| FR | 설명 |
|----|------|
| FR-10 | SuccessCriterion 데이터클래스 (metric/target/tolerance/comparator) |
| FR-11 | SuccessCriterion.evaluate() 자동 판정 |
| FR-12 | HypothesisManager.propose(): 새 가설 생성 |
| FR-13 | HypothesisManager.start_testing(): 테스팅 시작 |
| FR-14 | HypothesisManager.add_evidence(): 증거 추가 |
| FR-15 | HypothesisManager.judge(): 가설 판정 |
| FR-16 | HypothesisManager.revise(): 가설 수정 |

### decision.py
| FR | 설명 |
|----|------|
| FR-17 | DecisionType enum (COMPLETE/REFINE/RETHINK/PAUSE/ABORT) |
| FR-18 | Decision 데이터클래스 |
| FR-19 | DecisionEngine.decide(): Check 결과 기반 의사결정 |
| FR-20 | DecisionEngine._auto_decide(): 자동 판단 로직 |

## 4. 테스트 범위

- test_cycle.py: 상태 전이, 종료 조건, human checkpoints (12+)
- test_hypothesis.py: 가설 라이프사이클, SuccessCriterion (10+)
- test_decision.py: 자동 의사결정 로직 (8+)
