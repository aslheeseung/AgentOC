# [Design] pdca-engine — PDCA 사이클 엔진

- **Feature**: F07 pdca-engine
- **Phase**: Design
- **Date**: 2026-02-08

---

## 1. cycle.py — PDCACycleEngine

### 1.1 Enums

```python
class PDCAPhase(str, Enum):
    PLAN = "plan"
    DO = "do"
    CHECK = "check"
    ACT = "act"

class PDCASubPhase(str, Enum):
    P1_DECOMPOSE = "P1"
    P2_HYPOTHESIZE = "P2"
    P3_DESIGN = "P3"
    P4_CRITERIA = "P4"
    D1_SETUP = "D1"
    D2_EXECUTE = "D2"
    D3_MONITOR = "D3"
    D4_COLLECT = "D4"
    C1_VALIDATE = "C1"
    C2_TEST = "C2"
    C3_COMPARE = "C3"
    C4_CONVERGENCE = "C4"
    A1_INTERPRET = "A1"
    A2_DECIDE = "A2"
    A3_ADJUST = "A3"
    A4_LEARN = "A4"
```

### 1.2 예외

```python
class PDCAError(Exception): ...
class MaxIterationsExceeded(PDCAError):
    def __init__(self, card_id: str, cycle_number: int): ...
```

### 1.3 PDCACycleEngine

```python
class PDCACycleEngine:
    TRANSITIONS: dict[str, str]  # 16개 전이 규칙

    def __init__(self, config: PDCAConfig) -> None: ...
    def advance(self, card: ResearchCard) -> str: ...
    def needs_human(self, sub_phase: str) -> bool: ...
    def can_auto_advance(self, sub_phase: str) -> bool: ...
    def should_terminate(self, card: ResearchCard) -> bool: ...
    @staticmethod
    def _sub_to_phase(sub_phase: str) -> str: ...
    @staticmethod
    def _sub_to_action(sub_phase: str) -> str: ...
```

---

## 2. hypothesis.py — HypothesisManager

### 2.1 SuccessCriterion

```python
@dataclass
class SuccessCriterion:
    metric: str
    target: float
    tolerance: str          # "5%", "10 meV/atom"
    comparator: str = "within"  # "within", "less_than", "greater_than"
    source: str | None = None

    def evaluate(self, actual_value: float) -> bool: ...
```

### 2.2 HypothesisManager

```python
class HypothesisManager:
    def __init__(self, session_memory: SessionMemory) -> None: ...
    async def propose(self, card_id: str, statement: str,
                      success_criteria: list[dict] | None = None) -> Hypothesis: ...
    async def start_testing(self, hypothesis: Hypothesis) -> Hypothesis: ...
    async def add_evidence(self, hypothesis: Hypothesis,
                           evidence: dict, supports: bool) -> Hypothesis: ...
    async def judge(self, hypothesis: Hypothesis) -> HypothesisStatus: ...
    async def revise(self, hypothesis: Hypothesis,
                     new_statement: str) -> Hypothesis: ...
```

---

## 3. decision.py — DecisionEngine

### 3.1 DecisionType + Decision

```python
class DecisionType(str, Enum):
    COMPLETE = "complete"
    REFINE = "refine"
    RETHINK = "rethink"
    PAUSE = "pause"
    ABORT = "abort"

@dataclass
class Decision:
    type: DecisionType
    reasoning: str
    adjustments: dict[str, Any] | None = None
    new_hypotheses: list[str] | None = None
    confidence: float = 0.0
```

### 3.2 DecisionEngine

```python
class DecisionEngine:
    def __init__(self, config: PDCAConfig) -> None: ...
    def decide(self, card: ResearchCard) -> Decision: ...
    def _auto_decide(self, card: ResearchCard) -> DecisionType: ...
```

---

## 4. 공개 API (pdca/__init__.py)

```python
from .cycle import PDCACycleEngine, PDCAPhase, PDCASubPhase, PDCAError, MaxIterationsExceeded
from .hypothesis import HypothesisManager, SuccessCriterion
from .decision import DecisionEngine, DecisionType, Decision
```

---

## 5. 테스트 설계

### test_cycle.py (12 tests)
| Test | Description |
|------|-------------|
| test_transitions_complete | 16개 전이 모두 존재 |
| test_advance_p1_to_p2 | P1→P2 전진 |
| test_advance_a4_to_p1 | A4→P1 새 사이클 |
| test_advance_increments_cycle | 사이클 번호 증가 |
| test_advance_max_iterations | MaxIterationsExceeded 발생 |
| test_needs_human_default | 기본 human_checkpoints |
| test_needs_human_false | 체크포인트 아닌 단계 |
| test_can_auto_advance_auto_mode | auto_mode=True |
| test_can_auto_advance_manual_mode | auto_mode=False |
| test_should_terminate_max | 최대 반복 |
| test_should_terminate_no_active | 활성 가설 없음 |
| test_sub_to_phase | 서브페이즈→페이즈 매핑 |

### test_hypothesis.py (10 tests)
| Test | Description |
|------|-------------|
| test_success_criterion_within | tolerance % 평가 |
| test_success_criterion_less_than | less_than 평가 |
| test_success_criterion_greater_than | greater_than 평가 |
| test_success_criterion_absolute | 절대값 tolerance |
| test_propose | 새 가설 생성 |
| test_start_testing | PROPOSED → TESTING |
| test_add_evidence_for | 지지 증거 추가 |
| test_add_evidence_against | 반대 증거 추가 |
| test_judge_confirmed | 성공 기준 충족 → CONFIRMED |
| test_revise | 가설 수정 → 새 가설 |

### test_decision.py (8 tests)
| Test | Description |
|------|-------------|
| test_decision_type_values | enum 값 확인 |
| test_decide_all_confirmed | 전체 CONFIRMED → COMPLETE |
| test_decide_all_rejected | 전체 REJECTED → RETHINK |
| test_decide_partial | 일부 PARTIAL → REFINE |
| test_decide_mixed | 혼합 → REFINE |
| test_decide_no_hypotheses | 가설 없음 → PAUSE |
| test_decide_testing | TESTING 중 → PAUSE |
| test_decision_dataclass | Decision 필드 |

---

## 6. 파일 크기 예상

| File | Lines |
|------|-------|
| cycle.py | ~150 |
| hypothesis.py | ~180 |
| decision.py | ~100 |
| test_cycle.py | ~180 |
| test_hypothesis.py | ~200 |
| test_decision.py | ~150 |
