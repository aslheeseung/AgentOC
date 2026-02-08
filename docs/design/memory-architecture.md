# 메모리 아키텍처 설계

## 1. 개요

MatSci Agent Builder는 **3-tier 메모리 시스템**으로 세션 간 연속성을 보장한다. 연구자가 중간에 세션을 종료하더라도, 다음 세션에서 이전 연구 진행 상황을 자동으로 복원할 수 있다.

```
┌─────────────────────────────────────────────────┐
│                  Agent                          │
│                    │                            │
│    ┌───────────────┼───────────────┐            │
│    │               │               │            │
│    ▼               ▼               ▼            │
│ ┌──────┐    ┌──────────┐    ┌──────────┐       │
│ │Working│    │ Session  │    │Long-term │       │
│ │Memory │    │ Memory   │    │ Memory   │       │
│ │ (RAM) │    │ (SQLite) │    │(ChromaDB)│       │
│ └──┬───┘    └────┬─────┘    └────┬─────┘       │
│    │             │               │              │
│    │  flush()    │   embed()     │              │
│    └─────►───────┘───────►───────┘              │
└─────────────────────────────────────────────────┘
```

### 계층별 역할

| 계층 | 저장소 | 수명 | 용도 |
|------|--------|------|------|
| **Working Memory** | 인메모리 (dict) | 세션 내 | 현재 대화 컨텍스트, 실행 중인 태스크 결과 |
| **Session Memory** | SQLite | 세션 간 | Research Card, 가설, PDCA 사이클 이력, 세션 요약 |
| **Long-term Memory** | ChromaDB + SQLite | 영구 | 임베딩 기반 시맨틱 검색, 교훈(Lessons Learned) |

---

## 2. MemoryStore 인터페이스 (`memory/store.py`)

모든 메모리 계층이 구현해야 하는 통일된 인터페이스:

```python
class MemoryStore(ABC):
    @abstractmethod
    async def store(self, key: str, value: Any, metadata: dict = None) -> None:
        """키-값 쌍 저장. metadata로 분류/필터링 가능"""
        pass

    @abstractmethod
    async def retrieve(self, key: str) -> Any:
        """키로 정확한 값 조회"""
        pass

    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list[dict]:
        """시맨틱 검색 (Working은 키워드, Long-term은 벡터)"""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """키로 삭제"""
        pass

    @abstractmethod
    async def list_keys(self, prefix: str = None) -> list[str]:
        """키 목록 조회 (prefix 필터링 선택적)"""
        pass
```

---

## 3. Working Memory (`memory/working.py`)

### 설계

- **저장소**: Python `dict` (인메모리)
- **수명**: 세션 시작부터 종료까지
- **최대 크기**: 설정 가능 (기본 1000 항목, 초과 시 LRU 방출)
- **용도**: 현재 실행 중인 대화 컨텍스트, 중간 계산 결과

### 데이터 구조

```python
class WorkingMemory(MemoryStore):
    def __init__(self, max_size: int = 1000):
        self._store: OrderedDict[str, WorkingMemoryEntry] = OrderedDict()
        self.max_size = max_size

@dataclass
class WorkingMemoryEntry:
    key: str
    value: Any
    metadata: dict
    created_at: datetime
    access_count: int = 0
    last_accessed: datetime = None
```

### 주요 연산

| 연산 | 설명 |
|------|------|
| `store(key, value, metadata)` | 항목 저장, max_size 초과 시 LRU 방출 |
| `retrieve(key)` | 값 조회 + access_count 증가 |
| `search(query, top_k)` | 키워드 기반 매칭 (metadata 포함) |
| `flush_to_session(session_mem)` | 세션 종료 시 Session Memory로 이관 |
| `get_context(agent_name)` | 특정 Agent 관련 컨텍스트 추출 |

### 자동 flush 정책

세션 종료 시 Working Memory의 내용을 Session Memory로 이관한다:
- Research Card 관련 데이터 → `research_cards` 테이블
- 에이전트 실행 결과 → `pdca_cycles` 테이블
- 대화 요약 → `session_summaries` 테이블

---

## 4. Session Memory (`memory/session_mem.py`)

### 설계

- **저장소**: SQLite (`aiosqlite`)
- **수명**: 프로젝트 단위 영구 저장
- **경로**: `.matsci-builder/sessions/session.db`
- **용도**: Research Card, 가설 이력, PDCA 사이클, 세션 요약

### SQLite 스키마

```sql
-- Research Card: 연구 주제 추적의 핵심 단위
CREATE TABLE research_cards (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    main_question TEXT,
    status TEXT DEFAULT 'active',          -- active / completed / paused
    current_phase TEXT,                     -- plan / do / check / act
    current_sub_phase TEXT,                 -- P1~P4, D1~D4, C1~C4, A1~A4
    cycle_number INTEGER DEFAULT 1,
    data JSON,                              -- 전체 ResearchCard를 JSON 직렬화
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 가설 추적
CREATE TABLE hypotheses (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES research_cards(id) ON DELETE CASCADE,
    statement TEXT NOT NULL,
    status TEXT DEFAULT 'proposed',         -- proposed/testing/confirmed/partial/rejected/revised/archived
    evidence_for JSON DEFAULT '[]',
    evidence_against JSON DEFAULT '[]',
    success_criteria JSON DEFAULT '[]',
    confidence REAL DEFAULT 0.0,            -- 0.0 ~ 1.0
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- PDCA 사이클 이력
CREATE TABLE pdca_cycles (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES research_cards(id) ON DELETE CASCADE,
    cycle_number INTEGER NOT NULL,
    phase_data JSON,                        -- plan/do/check/act 각 단계 결과
    compute_cost REAL DEFAULT 0.0,          -- GPU-hours
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- 세션 요약 (세션 간 연속성)
CREATE TABLE session_summaries (
    id TEXT PRIMARY KEY,
    session_start TIMESTAMP NOT NULL,
    session_end TIMESTAMP,
    summary TEXT,                            -- LLM이 생성한 세션 요약
    active_card_ids JSON DEFAULT '[]',
    key_decisions JSON DEFAULT '[]',
    next_steps JSON DEFAULT '[]'
);

-- 인덱스
CREATE INDEX idx_cards_status ON research_cards(status);
CREATE INDEX idx_hypotheses_card ON hypotheses(card_id);
CREATE INDEX idx_hypotheses_status ON hypotheses(status);
CREATE INDEX idx_cycles_card ON pdca_cycles(card_id);
CREATE INDEX idx_sessions_time ON session_summaries(session_start);
```

### SessionMemory 클래스 핵심 메서드

```python
class SessionMemory(MemoryStore):
    async def init_db(self) -> None:
        """DB 초기화 (테이블 생성)"""

    # Research Card CRUD
    async def save_card(self, card: ResearchCard) -> None
    async def get_card(self, card_id: str) -> ResearchCard
    async def get_active_cards(self) -> list[ResearchCard]
    async def update_card_phase(self, card_id: str, phase: str, sub_phase: str) -> None

    # Hypothesis CRUD
    async def save_hypothesis(self, hypothesis: Hypothesis) -> None
    async def get_hypotheses(self, card_id: str) -> list[Hypothesis]
    async def update_hypothesis_status(self, hyp_id: str, status: str) -> None

    # PDCA Cycle
    async def save_cycle(self, cycle: PDCACycle) -> None
    async def get_cycles(self, card_id: str) -> list[PDCACycle]

    # Session
    async def save_session_summary(self, summary: SessionSummary) -> None
    async def get_last_session(self) -> SessionSummary | None
```

---

## 5. Long-term Memory (`memory/longterm.py`)

### 설계

- **저장소**: ChromaDB (벡터 임베딩) + SQLite (메타데이터)
- **수명**: 프로젝트 단위 영구
- **경로**: `.matsci-builder/vectordb/`
- **용도**: 시맨틱 검색, 교훈(Lessons Learned) 저장, 유사 연구 탐색

### ChromaDB Collection 설계

```python
class LongTermMemory(MemoryStore):
    COLLECTIONS = {
        "research_results": "연구 결과 임베딩 (시뮬레이션 결과, 분석 등)",
        "literature": "논문/문헌 임베딩",
        "lessons_learned": "과거 실패/성공 교훈",
        "agent_outputs": "Agent 출력물 임베딩",
    }
```

| Collection | 저장 내용 | 검색 사례 |
|------------|-----------|-----------|
| `research_results` | 시뮬레이션 결과, 물성 계산값 | "Si의 열전도율 관련 이전 결과" |
| `literature` | 논문 초록, 핵심 결과 | "페로브스카이트 안정성 연구" |
| `lessons_learned` | PDCA Act 단계의 교훈 | "MACE 사용 시 주의사항" |
| `agent_outputs` | Agent 실행 로그, 보고서 | "이전에 CHGNet으로 했던 계산" |

### 임베딩 전략

```
텍스트 입력 → LLM Provider의 embedding 모델 → 벡터 → ChromaDB 저장
                                                          │
                                                          ▼
시맨틱 쿼리 → 쿼리 임베딩 → ChromaDB 유사도 검색 → top-k 결과
```

- **임베딩 모델**: LLM Provider에 따라 다름
  - Anthropic: Voyage AI (또는 자체 임베딩)
  - OpenAI: `text-embedding-3-small`
  - Ollama: 로컬 임베딩 모델
- **청크 크기**: 512 토큰 (겹침 50 토큰)
- **메타데이터**: `card_id`, `agent_name`, `phase`, `timestamp` 등

### 주요 연산

```python
class LongTermMemory(MemoryStore):
    async def store(self, key: str, value: Any, metadata: dict = None) -> None:
        """텍스트를 임베딩하여 ChromaDB에 저장"""

    async def search(self, query: str, top_k: int = 5,
                     collection: str = None,
                     filters: dict = None) -> list[dict]:
        """시맨틱 유사도 검색"""

    async def store_lesson(self, lesson: str, card_id: str,
                           category: str) -> None:
        """PDCA Act 단계 교훈 저장"""

    async def find_similar_research(self, question: str) -> list[dict]:
        """유사한 이전 연구 탐색"""

    async def persist(self) -> None:
        """ChromaDB 데이터를 디스크에 영구 저장"""
```

---

## 6. Research Card (`memory/research_card.py`)

Research Card는 하나의 연구 질문을 추적하는 핵심 데이터 단위다. PDCA 사이클의 상태, 가설, 이력을 모두 담고 있다.

### 데이터 모델

```python
@dataclass
class ResearchCard:
    id: str                                   # UUID
    title: str                                # "Si 열전도율 계산"
    main_question: str                        # "Si의 열전도율은 얼마인가?"
    status: str                               # active / completed / paused

    # PDCA 상태
    current_phase: str                        # plan / do / check / act
    current_sub_phase: str                    # P1 ~ A4
    cycle_number: int = 1

    # 가설 추적
    hypotheses: list[Hypothesis] = field(default_factory=list)

    # DAG (실행 계획)
    task_dag: dict | None = None              # NetworkX DAG의 직렬화

    # 이력
    cycles: list[PDCACycle] = field(default_factory=list)
    lessons_learned: list[str] = field(default_factory=list)

    # 메타
    created_at: datetime
    updated_at: datetime
    total_compute_cost: float = 0.0           # GPU-hours
    tags: list[str] = field(default_factory=list)

@dataclass
class Hypothesis:
    id: str
    statement: str                            # "MACE-MP-0 large가 Si 열전도율을 5% 이내로 예측한다"
    status: HypothesisStatus                  # proposed → testing → confirmed/rejected
    evidence_for: list[dict] = field(default_factory=list)
    evidence_against: list[dict] = field(default_factory=list)
    success_criteria: list[dict] = field(default_factory=list)
    confidence: float = 0.0
    created_at: datetime
    updated_at: datetime
```

### Research Card 라이프사이클

```
[생성] → active
   │
   ├── PDCA Cycle 1: P1→P2→P3→P4→D1→D2→D3→D4→C1→C2→C3→C4→A1→A2→A3→A4
   │                                                              │
   │                                                    ┌────────┤
   │                                                    │        │
   │                                              [수렴?]   [미수렴]
   │                                                │        │
   │                                          completed   cycle_number++
   │                                                      → P1 (다음 사이클)
   │
   ├── paused (연구자가 일시 중지)
   │
   └── completed (연구 질문 해결)
```

### ResearchCardManager

```python
class ResearchCardManager:
    """Research Card CRUD + 비즈니스 로직"""

    async def create(self, title: str, question: str) -> ResearchCard
    async def get(self, card_id: str) -> ResearchCard
    async def get_active(self) -> list[ResearchCard]
    async def update_phase(self, card_id: str, phase: str, sub_phase: str) -> None
    async def add_hypothesis(self, card_id: str, hypothesis: Hypothesis) -> None
    async def update_hypothesis(self, hyp_id: str, status: str, evidence: dict) -> None
    async def add_lesson(self, card_id: str, lesson: str) -> None
    async def complete(self, card_id: str) -> None
    async def pause(self, card_id: str) -> None
    async def resume(self, card_id: str) -> None
```

---

## 7. MemoryManager — 통합 관리

```python
class MemoryManager:
    """3-tier 메모리의 통합 관리"""

    def __init__(self, config: MemoryConfig):
        self.working = WorkingMemory(max_size=config.working_max_size)
        self.session = SessionMemory(db_path=config.session_history_path)
        self.longterm = LongTermMemory(
            persist_dir=config.vector_store.persist_dir,
            embedding_model=config.vector_store.embedding_model
        )
        self.research_cards = ResearchCardManager(self.session)

    async def restore(self) -> None:
        """세션 시작 시 이전 상태 복원"""
        # 1. Session Memory DB 연결
        await self.session.init_db()
        # 2. Long-term Memory 로드
        await self.longterm.load()
        # 3. 마지막 세션 요약을 Working Memory에 로드
        last_session = await self.session.get_last_session()
        if last_session:
            await self.working.store(
                "last_session_summary",
                last_session.summary,
                {"type": "session_context"}
            )

    async def flush(self) -> None:
        """세션 종료 시 메모리 이관"""
        # 1. Working → Session
        await self.working.flush_to_session(self.session)
        # 2. 중요 결과 → Long-term 임베딩
        important_items = self.working.get_important()
        for item in important_items:
            await self.longterm.store(
                key=item.key,
                value=item.value,
                metadata=item.metadata
            )
        # 3. Vector Store 영구 저장
        await self.longterm.persist()
```

---

## 8. 메모리 사용 시나리오

### 시나리오 1: 새 연구 시작

```
연구자: "BaTiO3의 강유전 전이 온도를 예측해줘"
    │
    ▼
[PM Agent]
    ├── ResearchCard 생성 → Session Memory 저장
    ├── Long-term Memory 검색: "이전에 BaTiO3 관련 연구가 있었나?"
    │   └── 있으면 → 이전 교훈/결과 Working Memory에 로드
    └── Working Memory에 현재 컨텍스트 저장
```

### 시나리오 2: 세션 재개

```
[세션 시작]
    │
    ├── Session Memory에서 활성 Research Card 복원
    ├── 마지막 세션 요약 로드
    ├── "이전 세션에서 BaTiO3 PDCA D2 단계까지 진행했습니다.
    │    MACE MD를 실행 중이었습니다. 계속 진행하시겠습니까?"
    └── Working Memory에 컨텍스트 복원
```

### 시나리오 3: 유사 연구 참고

```
[Planner Agent]
    │
    ├── Long-term Memory에서 유사 연구 탐색
    │   └── "SrTiO3 열전도율 계산" 연구에서 사용한 DAG 발견
    │
    └── 이전 DAG를 참고하여 새 DAG 생성
        (교훈: "MACE large가 정확도가 더 좋았다")
```

---

## 9. 파일 경로 구조

```
프로젝트/
├── matsci-builder.yaml              # 설정 파일
└── .matsci-builder/                 # 런타임 데이터 (gitignore 권장)
    ├── sessions/
    │   └── session.db               # SQLite (Session Memory)
    ├── vectordb/                    # ChromaDB 데이터
    │   ├── chroma.sqlite3
    │   └── collections/
    └── lessons.yaml                 # 교훈 백업 (사람이 읽을 수 있는 형태)
```
