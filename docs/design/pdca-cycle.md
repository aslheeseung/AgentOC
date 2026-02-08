# PDCA 사이클 엔진 설계

## 1. 개요

PDCA(Plan-Do-Check-Act) 사이클 엔진은 재료과학 연구의 **반복적 가설-실험-검증** 과정을 체계적으로 관리하는 상태 머신이다. Research PM Agent가 이 엔진을 사용하여 연구 진행을 조율한다.

### 왜 PDCA인가?

재료과학 연구는 본질적으로 반복적이다:
1. 가설을 세우고 (Plan)
2. 시뮬레이션/실험을 수행하고 (Do)
3. 결과를 검증하고 (Check)
4. 다음 방향을 결정한다 (Act)

이 사이클이 수렴할 때까지 반복된다. PDCA 엔진은 이 과정을 자동화하면서도, 중요한 결정 지점에서는 연구자의 판단을 요청한다.

---

## 2. PDCA 상태 머신

### 2.1 Phase와 SubPhase

```
PDCA Phase      SubPhase (16단계)
─────────────────────────────────────────
Plan            P1: 연구 질문 분해
                P2: 가설 수립
                P3: 실험 설계 (DAG 생성)
                P4: 성공 기준 정의
─────────────────────────────────────────
Do              D1: 환경 준비 (구조 생성 등)
                D2: DAG 실행 (시뮬레이션/ML)
                D3: 실행 모니터링
                D4: 데이터 수집
─────────────────────────────────────────
Check           C1: 물리 검증 (규칙 기반)
                C2: 가설 판정 (성공 기준 대비)
                C3: 문헌 비교 (기존 연구 대비)
                C4: 수렴성 평가
─────────────────────────────────────────
Act             A1: 결과 해석
                A2: 방향 결정 (계속/수정/종료)
                A3: 파라미터 조정
                A4: 교훈 저장
─────────────────────────────────────────
```

### 2.2 상태 전이 다이어그램

```
┌──────────────────── PLAN ────────────────────┐
│                                               │
│  P1 ──► P2 ──► P3 ──► P4 ──┐                │
│  연구질문  가설수립  실험설계  성공기준       │
│  분해                                        │
└──────────────────────────────┼────────────────┘
                               │
                               ▼
┌──────────────────── DO ──────────────────────┐
│                                               │
│  D1 ──► D2 ──► D3 ──► D4 ──┐                │
│  환경준비  DAG실행  모니터링  데이터수집       │
│                                               │
└──────────────────────────────┼────────────────┘
                               │
                               ▼
┌──────────────────── CHECK ───────────────────┐
│                                               │
│  C1 ──► C2 ──► C3 ──► C4 ──┐                │
│  물리검증  가설판정  문헌비교  수렴평가       │
│                                               │
└──────────────────────────────┼────────────────┘
                               │
                               ▼
┌──────────────────── ACT ─────────────────────┐
│                                               │
│  A1 ──► A2 ──► A3 ──► A4 ──┐                │
│  결과해석  방향결정  파라미터  교훈저장       │
│                     조정                      │
└──────────────────────────────┼────────────────┘
                               │
                     ┌─────────┤
                     │         │
                 [수렴]    [미수렴]
                     │         │
                     ▼         ▼
               completed    P1 (cycle_number++)
                            다음 사이클 시작
```

### 2.3 전이 테이블

```python
TRANSITIONS = {
    # Plan
    "P1": "P2",   # 질문 분해 → 가설 수립
    "P2": "P3",   # 가설 수립 → 실험 설계
    "P3": "P4",   # 실험 설계 → 성공 기준
    "P4": "D1",   # 성공 기준 → Do 시작

    # Do
    "D1": "D2",   # 환경 준비 → DAG 실행
    "D2": "D3",   # DAG 실행 → 모니터링
    "D3": "D4",   # 모니터링 → 데이터 수집
    "D4": "C1",   # 데이터 수집 → Check 시작

    # Check
    "C1": "C2",   # 물리 검증 → 가설 판정
    "C2": "C3",   # 가설 판정 → 문헌 비교
    "C3": "C4",   # 문헌 비교 → 수렴 평가
    "C4": "A1",   # 수렴 평가 → Act 시작

    # Act
    "A1": "A2",   # 결과 해석 → 방향 결정
    "A2": "A3",   # 방향 결정 → 파라미터 조정
    "A3": "A4",   # 파라미터 조정 → 교훈 저장
    "A4": "P1",   # 교훈 저장 → 다음 사이클 Plan (또는 완료)
}
```

---

## 3. PDCACycleEngine (`pdca/cycle.py`)

### 핵심 클래스

```python
class PDCACycleEngine:
    """PDCA 사이클 상태 머신"""

    def __init__(self, config: PDCAConfig):
        self.config = config

    def advance(self, card: ResearchCard) -> PDCASubPhase:
        """다음 서브페이즈로 전진"""
        current = card.current_sub_phase
        next_sub = self.TRANSITIONS[current]

        if next_sub == "P1":
            # A4 → P1: 새 사이클 시작
            card.cycle_number += 1
            if card.cycle_number > self.config.max_iterations:
                raise MaxIterationsExceeded(card.id, card.cycle_number)

        card.current_sub_phase = next_sub
        card.current_phase = self._sub_to_phase(next_sub)
        card.updated_at = datetime.now()
        return next_sub

    def needs_human(self, sub_phase: str) -> bool:
        """이 시점에서 연구자 확인이 필요한가?"""
        phase = self._sub_to_phase(sub_phase)
        action = self._sub_to_action(sub_phase)
        checkpoint = f"{phase}.{action}"
        return checkpoint in self.config.human_checkpoints

    def can_auto_advance(self, sub_phase: str) -> bool:
        """자동 모드에서 이 단계를 자동 진행 가능한가?"""
        if self.config.auto_mode:
            return not self.needs_human(sub_phase)
        return False

    def should_terminate(self, card: ResearchCard) -> bool:
        """사이클을 종료해야 하는가?"""
        # 최대 반복 초과
        if card.cycle_number > self.config.max_iterations:
            return True
        # 모든 가설이 confirmed/rejected
        active = [h for h in card.hypotheses if h.status in ("proposed", "testing")]
        return len(active) == 0

    @staticmethod
    def _sub_to_phase(sub_phase: str) -> str:
        """SubPhase → Phase 매핑"""
        prefix = sub_phase[0]
        return {"P": "plan", "D": "do", "C": "check", "A": "act"}[prefix]

    @staticmethod
    def _sub_to_action(sub_phase: str) -> str:
        """SubPhase → 액션 이름 매핑"""
        ACTIONS = {
            "P1": "decompose", "P2": "hypothesize", "P3": "design", "P4": "criteria",
            "D1": "setup", "D2": "execute", "D3": "monitor", "D4": "collect",
            "C1": "validate", "C2": "test", "C3": "compare", "C4": "convergence",
            "A1": "interpret", "A2": "decision", "A3": "adjust", "A4": "learn",
        }
        return ACTIONS[sub_phase]
```

### Human Checkpoint 기본값

```yaml
# matsci-builder.yaml
pdca:
  auto_mode: false
  max_iterations: 10
  human_checkpoints:
    - "plan.hypothesize"    # P2: 가설 확인
    - "act.decision"        # A2: 방향 결정 (계속/수정/종료)
```

---

## 4. 가설 라이프사이클 (`pdca/hypothesis.py`)

### 4.1 가설 상태

```
proposed ──► testing ──► confirmed
    │            │          │
    │            ├──► partial (일부만 맞음)
    │            │
    │            └──► rejected
    │
    └──► revised (수정됨, 새 가설 생성)
              │
              └──► archived (더 이상 추적 안 함)
```

### 4.2 HypothesisManager

```python
class HypothesisManager:
    """가설 라이프사이클 관리"""

    async def propose(self, card_id: str, statement: str,
                      success_criteria: list[dict]) -> Hypothesis:
        """새 가설 제안 (P2 단계)"""
        # success_criteria 예시:
        # [{"metric": "thermal_conductivity", "target": 150, "tolerance": "5%"}]

    async def start_testing(self, hyp_id: str) -> None:
        """가설 테스팅 시작 (D2 단계)"""

    async def add_evidence(self, hyp_id: str, evidence: dict,
                           supports: bool) -> None:
        """증거 추가 (C1~C3 단계)"""
        # evidence 예시:
        # {"source": "mace_md", "value": 148.5, "unit": "W/mK"}

    async def judge(self, hyp_id: str) -> HypothesisStatus:
        """가설 판정 (C2 단계) — 성공 기준 대비 자동 판정"""

    async def revise(self, hyp_id: str, new_statement: str) -> Hypothesis:
        """가설 수정 (A3 단계) — 기존 가설 archived, 새 가설 생성"""
```

### 4.3 성공 기준 (Success Criteria)

```python
@dataclass
class SuccessCriterion:
    metric: str          # "thermal_conductivity", "energy_mae"
    target: float        # 목표값
    tolerance: str       # "5%", "10 meV/atom" 등
    comparator: str      # "within", "less_than", "greater_than"
    source: str | None   # "literature", "experiment" 등

    def evaluate(self, actual_value: float) -> bool:
        """실제 값이 기준을 만족하는지 판정"""
```

---

## 5. 의사결정 트리 (`pdca/decision.py`)

### 5.1 A2 (방향 결정) 의사결정 로직

Act 단계의 A2에서 다음 행동을 결정한다:

```
                    [A2: 방향 결정]
                         │
              ┌──────────┼──────────┐
              │          │          │
         [모든 가설   [일부 가설  [모든 가설
          confirmed]  partial]   rejected]
              │          │          │
              ▼          ▼          ▼
          COMPLETE    REFINE     RETHINK
              │          │          │
              │          │          │
         연구 완료    파라미터     가설 재수립
         보고서 생성   조정 후     (새 접근법)
                     다음 사이클   다음 사이클
```

### 5.2 DecisionEngine

```python
class DecisionType(str, Enum):
    COMPLETE = "complete"       # 연구 완료 → 보고서 생성
    REFINE = "refine"           # 파라미터 조정 후 재실행
    RETHINK = "rethink"         # 새 가설/접근법으로 재시작
    PAUSE = "pause"             # 연구자에게 판단 위임
    ABORT = "abort"             # 연구 중단

class DecisionEngine:
    """PDCA Act 단계의 의사결정"""

    async def decide(self, card: ResearchCard,
                     check_results: dict) -> Decision:
        """Check 결과를 기반으로 다음 행동 결정"""

    def _auto_decide(self, card: ResearchCard,
                     check_results: dict) -> DecisionType:
        """자동 판단 로직"""
        confirmed = [h for h in card.hypotheses if h.status == "confirmed"]
        rejected = [h for h in card.hypotheses if h.status == "rejected"]
        partial = [h for h in card.hypotheses if h.status == "partial"]

        if len(confirmed) == len(card.hypotheses):
            return DecisionType.COMPLETE
        elif rejected and not confirmed and not partial:
            return DecisionType.RETHINK
        elif partial or (confirmed and rejected):
            return DecisionType.REFINE
        else:
            return DecisionType.PAUSE  # 판단 불가 → 사람에게 위임

    async def _human_decide(self, card: ResearchCard,
                            options: list[DecisionType]) -> DecisionType:
        """연구자에게 선택지 제시"""

@dataclass
class Decision:
    type: DecisionType
    reasoning: str                # LLM이 생성한 판단 근거
    adjustments: dict | None      # REFINE일 때 조정할 파라미터
    new_hypotheses: list | None   # RETHINK일 때 새 가설 후보
    confidence: float             # 판단 확신도 (0~1)
```

---

## 6. Research PM Agent와의 연동

### PM Agent의 PDCA 관리 흐름

```python
class ResearchPMAgent(BaseAgent):
    """PDCA 사이클을 관리하는 프로젝트 매니저 Agent"""

    def __init__(self, ...):
        self.pdca_engine = PDCACycleEngine(config.pdca)
        self.hypothesis_mgr = HypothesisManager(memory)
        self.decision_engine = DecisionEngine(config.pdca)
        self.active_cards: dict[str, ResearchCard] = {}

    async def execute(self, message: AgentMessage) -> AgentMessage:
        """메시지에 따라 적절한 PDCA 행동 수행"""

    async def handle_new_question(self, question: str) -> ResearchCard:
        """새 연구 질문 → Research Card 생성 + P1 시작"""

    async def advance_phase(self, card_id: str) -> AgentMessage:
        """현재 서브페이즈의 작업 완료 → 다음 서브페이즈로 전진"""
        card = self.active_cards[card_id]
        next_sub = self.pdca_engine.advance(card)

        if self.pdca_engine.needs_human(next_sub):
            return AgentMessage(
                sender="pm", receiver="human",
                action="request_approval",
                payload={"card": card, "sub_phase": next_sub}
            )

        return await self._execute_sub_phase(card, next_sub)

    async def _execute_sub_phase(self, card: ResearchCard,
                                  sub_phase: str) -> AgentMessage:
        """서브페이즈별 실행 로직 — 해당 Agent에 작업 위임"""
        handlers = {
            "P1": self._plan_decompose,
            "P2": self._plan_hypothesize,
            "P3": self._plan_design,
            "P4": self._plan_criteria,
            "D1": self._do_setup,
            "D2": self._do_execute,
            # ...
        }
        return await handlers[sub_phase](card)
```

### 서브페이즈별 위임 대상

| SubPhase | PM Agent가 위임하는 Agent | 행동 |
|----------|--------------------------|------|
| P1 | LLM (자체 처리) | 연구 질문을 하위 질문으로 분해 |
| P2 | LLM (자체 처리) | 가설 수립, 연구자 확인 요청 |
| P3 | Planner Agent | 자연어 → DAG 변환 |
| P4 | LLM (자체 처리) | 성공 기준 정의 |
| D1 | Structure Agent | 구조 생성/준비 |
| D2 | Router → 각 Agent | DAG 노드별 Agent 실행 |
| D3 | PM (자체 모니터링) | 진행률, 에러 감시 |
| D4 | PM (자체 수집) | Agent 결과 수집/정리 |
| C1 | Validator Agent | 물리 법칙 기반 검증 |
| C2 | HypothesisManager | 성공 기준 대비 판정 |
| C3 | Literature Agent | 문헌 값과 비교 |
| C4 | PM (자체 판단) | 수렴 여부 판단 |
| A1 | LLM (자체 처리) | 결과 해석 요약 |
| A2 | DecisionEngine | 다음 방향 결정 |
| A3 | PM + 해당 Agent | 파라미터 조정 |
| A4 | LongTermMemory | 교훈 저장 |

---

## 7. 설정 옵션 요약

```yaml
pdca:
  # true면 human_checkpoints 외에는 모두 자동 진행
  auto_mode: false

  # 최대 PDCA 반복 횟수 (무한 루프 방지)
  max_iterations: 10

  # 이 시점에서 반드시 연구자 확인을 받는다
  human_checkpoints:
    - "plan.hypothesize"    # P2: 가설이 타당한지 확인
    - "act.decision"        # A2: 다음 방향을 연구자가 결정

  # 선택적 추가 체크포인트 예시:
  # - "plan.design"         # P3: DAG가 적절한지 확인
  # - "check.convergence"   # C4: 수렴 판단에 연구자 참여
  # - "do.execute"          # D2: 실행 전 최종 확인 (비용이 큰 DFT 등)
```

---

## 8. 에러 처리 및 복구

### 실행 실패 시

```
[D2 실행 중 Agent 실패]
    │
    ├── 재시도 가능? → 최대 3회 재시도
    │
    ├── 대체 Agent 있음? → fallback Agent로 전환
    │   예: MACE 실패 → CHGNet으로 전환
    │
    ├── 복구 불가? → D2 상태에서 멈추고 연구자에게 보고
    │
    └── Research Card에 에러 이력 기록
```

### 세션 중단 복구

```
[비정상 종료 후 재시작]
    │
    ├── Session Memory에서 마지막 상태 복원
    ├── Research Card의 current_sub_phase 확인
    ├── 해당 서브페이즈부터 재개
    └── "이전 세션에서 D2 단계가 중단되었습니다. 재실행하시겠습니까?"
```
