# [Plan] memory-system (F05)

- **Feature**: F05 memory-system
- **Date**: 2026-02-08
- **Dependencies**: F01 config-system (completed)

---

## 1. Overview

3-tier 메모리 시스템 (Working → Session → Long-term)과 Research Card 데이터모델을 구현한다.

- `memory/store.py`: MemoryStore ABC (인터페이스)
- `memory/working.py`: Working Memory (인메모리 OrderedDict, LRU)
- `memory/session_mem.py`: Session Memory (SQLite via aiosqlite)
- `memory/longterm.py`: Long-term Memory (ChromaDB)
- `memory/research_card.py`: ResearchCard/Hypothesis 데이터모델 + ResearchCardManager

---

## 2. Functional Requirements

### store.py
| ID | Requirement |
|----|-------------|
| FR-01 | MemoryStore ABC: store, retrieve, search, delete, list_keys |

### working.py
| ID | Requirement |
|----|-------------|
| FR-02 | WorkingMemoryEntry dataclass (key, value, metadata, created_at, access_count, last_accessed) |
| FR-03 | WorkingMemory(MemoryStore): 인메모리 OrderedDict |
| FR-04 | LRU eviction (max_size 초과 시) |
| FR-05 | 키워드 기반 search |
| FR-06 | get_context(agent_name) |
| FR-07 | flush_to_session(session_mem) |

### session_mem.py
| ID | Requirement |
|----|-------------|
| FR-08 | SessionMemory(MemoryStore): SQLite via aiosqlite |
| FR-09 | init_db(): 4개 테이블 생성 (research_cards, hypotheses, pdca_cycles, session_summaries) |
| FR-10 | Research Card CRUD (save_card, get_card, get_active_cards, update_card_phase) |
| FR-11 | Hypothesis CRUD (save_hypothesis, get_hypotheses, update_hypothesis_status) |
| FR-12 | Session summary (save_session_summary, get_last_session) |

### longterm.py
| ID | Requirement |
|----|-------------|
| FR-13 | LongTermMemory(MemoryStore): ChromaDB wrapper |
| FR-14 | 4 collections: research_results, literature, lessons_learned, agent_outputs |
| FR-15 | store_lesson(), find_similar_research() |
| FR-16 | persist(): ChromaDB 영구 저장 |

### research_card.py
| ID | Requirement |
|----|-------------|
| FR-17 | ResearchCard dataclass |
| FR-18 | Hypothesis dataclass |
| FR-19 | HypothesisStatus Enum |
| FR-20 | PDCACycleRecord dataclass (이력 저장용) |
| FR-21 | SessionSummary dataclass |
| FR-22 | ResearchCardManager (create, get, get_active, update_phase, add_hypothesis, complete, pause, resume) |

---

## 3. Risks

| Risk | Mitigation |
|------|------------|
| aiosqlite 설치 필요 | pyproject.toml에 추가 |
| chromadb 설치 필요 | Optional import, 없으면 stub |
| Session Memory 테스트에 실제 SQLite 필요 | tmp_path fixture 사용 |
| LongTermMemory 테스트에 ChromaDB 필요 | ephemeral client 사용 |

---

## 4. Scope

### In Scope
- 5개 소스 파일 (memory/ 패키지)
- `memory/__init__.py`: 공개 API
- `tests/test_memory/test_store.py`
- `tests/test_memory/test_working.py`
- `tests/test_memory/test_session_mem.py`
- `tests/test_memory/test_research_card.py`
- `tests/test_memory/test_longterm.py`

### Out of Scope
- MemoryManager 통합 클래스 (F06 session-cli에서)
- 실제 임베딩 모델 연결 (stub으로 구현)
