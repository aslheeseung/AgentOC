# [Design] memory-system (F05)

- **Feature**: F05 memory-system
- **Date**: 2026-02-08
- **Source Files**: `memory/store.py`, `memory/working.py`, `memory/session_mem.py`, `memory/longterm.py`, `memory/research_card.py`
- **Test Files**: 5개 테스트 파일

---

## 1. store.py — MemoryStore ABC

```python
class MemoryStore(ABC):
    @abstractmethod
    async def store(self, key: str, value: Any, metadata: dict | None = None) -> None: ...
    @abstractmethod
    async def retrieve(self, key: str) -> Any: ...
    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]: ...
    @abstractmethod
    async def delete(self, key: str) -> bool: ...
    @abstractmethod
    async def list_keys(self, prefix: str | None = None) -> list[str]: ...
```

---

## 2. research_card.py — Data Models

```python
class HypothesisStatus(str, Enum):
    PROPOSED = "proposed"
    TESTING = "testing"
    CONFIRMED = "confirmed"
    PARTIAL = "partial"
    REJECTED = "rejected"
    REVISED = "revised"
    ARCHIVED = "archived"

@dataclass
class Hypothesis:
    id: str
    statement: str
    status: HypothesisStatus
    evidence_for: list[dict] = field(default_factory=list)
    evidence_against: list[dict] = field(default_factory=list)
    success_criteria: list[dict] = field(default_factory=list)
    confidence: float = 0.0
    created_at: datetime
    updated_at: datetime

@dataclass
class ResearchCard:
    id: str
    title: str
    main_question: str
    status: str  # active / completed / paused
    current_phase: str  # plan / do / check / act
    current_sub_phase: str  # P1~A4
    cycle_number: int = 1
    hypotheses: list[Hypothesis] = field(default_factory=list)
    task_dag: dict | None = None
    cycles: list[PDCACycleRecord] = field(default_factory=list)
    lessons_learned: list[str] = field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    total_compute_cost: float = 0.0
    tags: list[str] = field(default_factory=list)

@dataclass
class PDCACycleRecord:
    id: str
    card_id: str
    cycle_number: int
    phase_data: dict[str, Any] = field(default_factory=dict)
    compute_cost: float = 0.0
    started_at: datetime | None = None
    completed_at: datetime | None = None

@dataclass
class SessionSummary:
    id: str
    session_start: datetime
    session_end: datetime | None = None
    summary: str = ""
    active_card_ids: list[str] = field(default_factory=list)
    key_decisions: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)

class ResearchCardManager:
    def __init__(self, session_memory: SessionMemory) -> None
    async def create(self, title: str, question: str) -> ResearchCard
    async def get(self, card_id: str) -> ResearchCard | None
    async def get_active(self) -> list[ResearchCard]
    async def update_phase(self, card_id: str, phase: str, sub_phase: str) -> None
    async def add_hypothesis(self, card_id: str, hypothesis: Hypothesis) -> None
    async def complete(self, card_id: str) -> None
    async def pause(self, card_id: str) -> None
    async def resume(self, card_id: str) -> None
```

---

## 3. working.py — Working Memory

```python
@dataclass
class WorkingMemoryEntry:
    key: str
    value: Any
    metadata: dict[str, Any]
    created_at: datetime
    access_count: int = 0
    last_accessed: datetime | None = None

class WorkingMemory(MemoryStore):
    def __init__(self, max_size: int = 1000) -> None
    async def store(self, key, value, metadata=None) -> None  # LRU eviction
    async def retrieve(self, key) -> Any
    async def search(self, query, top_k=5) -> list[dict]
    async def delete(self, key) -> bool
    async def list_keys(self, prefix=None) -> list[str]
    def get_context(self, agent_name: str) -> list[WorkingMemoryEntry]
    async def flush_to_session(self, session_mem: SessionMemory) -> int
```

---

## 4. session_mem.py — Session Memory

```python
class SessionMemory(MemoryStore):
    def __init__(self, db_path: str) -> None
    async def init_db(self) -> None  # 4 tables + 5 indices
    async def close(self) -> None

    # MemoryStore interface
    async def store(self, key, value, metadata=None) -> None
    async def retrieve(self, key) -> Any
    async def search(self, query, top_k=5) -> list[dict]
    async def delete(self, key) -> bool
    async def list_keys(self, prefix=None) -> list[str]

    # Research Card
    async def save_card(self, card: ResearchCard) -> None
    async def get_card(self, card_id: str) -> ResearchCard | None
    async def get_active_cards(self) -> list[ResearchCard]
    async def update_card_phase(self, card_id, phase, sub_phase) -> None

    # Hypothesis
    async def save_hypothesis(self, hypothesis: Hypothesis) -> None
    async def get_hypotheses(self, card_id: str) -> list[Hypothesis]
    async def update_hypothesis_status(self, hyp_id, status) -> None

    # Session
    async def save_session_summary(self, summary: SessionSummary) -> None
    async def get_last_session(self) -> SessionSummary | None
```

---

## 5. longterm.py — Long-term Memory

```python
class LongTermMemory(MemoryStore):
    COLLECTIONS = ["research_results", "literature", "lessons_learned", "agent_outputs"]

    def __init__(self, persist_dir: str, embedding_model: str | None = None) -> None
    async def init(self) -> None

    # MemoryStore interface
    async def store(self, key, value, metadata=None) -> None
    async def retrieve(self, key) -> Any
    async def search(self, query, top_k=5) -> list[dict]
    async def delete(self, key) -> bool
    async def list_keys(self, prefix=None) -> list[str]

    # Domain-specific
    async def store_lesson(self, lesson: str, card_id: str, category: str) -> None
    async def find_similar_research(self, question: str, top_k: int = 5) -> list[dict]
    async def persist(self) -> None
```

---

## 6. Test Specifications

### test_store.py (3개)
| # | Test | Description |
|---|------|-------------|
| 1 | test_cannot_instantiate | ABC 직접 인스턴스화 불가 |
| 2 | test_has_abstract_methods | 5개 메서드 확인 |
| 3 | test_concrete_implementation | 구체 클래스 검증 |

### test_working.py (9개)
| # | Test | Description |
|---|------|-------------|
| 1 | test_store_and_retrieve | 저장 + 조회 |
| 2 | test_retrieve_not_found | 없는 키 조회 |
| 3 | test_lru_eviction | max_size 초과 시 LRU 방출 |
| 4 | test_search_keyword | 키워드 기반 검색 |
| 5 | test_delete | 삭제 |
| 6 | test_list_keys | 전체/prefix 키 목록 |
| 7 | test_get_context | agent_name으로 필터 |
| 8 | test_access_count | retrieve 시 access_count 증가 |
| 9 | test_entry_dataclass | WorkingMemoryEntry 필드 확인 |

### test_session_mem.py (10개)
| # | Test | Description |
|---|------|-------------|
| 1 | test_init_db | 테이블 생성 |
| 2 | test_store_retrieve | 일반 key-value |
| 3 | test_delete | 삭제 |
| 4 | test_list_keys | 키 목록 |
| 5 | test_save_get_card | Research Card 저장/조회 |
| 6 | test_get_active_cards | active 카드만 조회 |
| 7 | test_update_card_phase | phase 업데이트 |
| 8 | test_save_get_hypotheses | Hypothesis CRUD |
| 9 | test_update_hypothesis_status | 상태 업데이트 |
| 10 | test_session_summary | 세션 요약 저장/조회 |

### test_research_card.py (8개)
| # | Test | Description |
|---|------|-------------|
| 1 | test_research_card_creation | 기본 생성 |
| 2 | test_hypothesis_creation | Hypothesis 생성 |
| 3 | test_hypothesis_status_enum | 7개 값 확인 |
| 4 | test_pdca_cycle_record | PDCACycleRecord 생성 |
| 5 | test_session_summary | SessionSummary 생성 |
| 6 | test_manager_create | ResearchCardManager.create() |
| 7 | test_manager_get_active | 활성 카드 조회 |
| 8 | test_manager_update_phase | phase 업데이트 |

### test_longterm.py (6개)
| # | Test | Description |
|---|------|-------------|
| 1 | test_init_collections | 4개 collection 초기화 |
| 2 | test_store_and_search | 저장 + 검색 |
| 3 | test_store_lesson | 교훈 저장 |
| 4 | test_delete | 삭제 |
| 5 | test_list_keys | 키 목록 |
| 6 | test_persist | 영구 저장 |

---

## 7. Design Checklist (Gap Analysis 기준)

- store.py: 1 ABC + 5 abstract methods = 6
- research_card.py: 4 dataclasses + 1 enum + 1 manager (8 methods) = 14
- working.py: 1 dataclass + 1 class (7 methods) = 9
- session_mem.py: 1 class (15 methods) = 16
- longterm.py: 1 class (10 methods) = 11
- __init__.py: ~15 exports = 15
- tests: 36 tests total

**Total design items: ~71 + 36 tests**
