# [Plan] message-registry (F04)

- **Feature**: F04 message-registry
- **Date**: 2026-02-08
- **Dependencies**: F02 core-agent (completed), F03 tool-system (completed)

---

## 1. Overview

Agent 간 통신 프로토콜(`AgentMessage`)과 Agent 중앙 레지스트리(`AgentRegistry`)를 구현한다.

- `core/message.py`: Agent 간 표준 메시지 프로토콜
- `core/registry.py`: Config 기반 Agent 인스턴스 관리

---

## 2. Functional Requirements

### message.py

| ID | Requirement |
|----|-------------|
| FR-01 | MessageStatus Enum (PENDING, IN_PROGRESS, COMPLETED, FAILED, NEEDS_HUMAN) |
| FR-02 | AgentMessage dataclass (sender, receiver, action, payload, id, timestamp, status, result, artifacts, error, parent_id, research_card_id) |
| FR-03 | AgentMessage 자동 필드 (id=UUID, timestamp=now, status=PENDING) |
| FR-04 | create_reply() 메서드 (parent_id 자동 연결) |
| FR-05 | mark_completed() / mark_failed() 편의 메서드 |

### registry.py

| ID | Requirement |
|----|-------------|
| FR-06 | AgentRegistry 클래스 (config 기반 초기화) |
| FR-07 | register(name, agent) 메서드 (런타임 등록) |
| FR-08 | get(name) 메서드 |
| FR-09 | list_available() 메서드 (capabilities 반환) |
| FR-10 | build_all(llm, memory) — Config의 agents 섹션 기반 전체 빌드 |
| FR-11 | has(name) 존재 확인 |
| FR-12 | RegistryError, AgentNotFoundError 에러 클래스 |

---

## 3. Risks

| Risk | Mitigation |
|------|------------|
| Agent 클래스가 아직 구현되지 않음 (F08~F11) | AGENT_CLASS_MAP을 빈 dict로 시작. 나중에 Agent가 추가되면 등록 |
| build_all()에서 Agent 생성 실패 | try/except로 개별 실패 처리, 로그 경고 |
| memory 파라미터가 아직 없음 (F05) | build_all()의 memory를 Optional로 처리 |

---

## 4. Scope

### In Scope
- `core/message.py`: MessageStatus, AgentMessage
- `core/registry.py`: AgentRegistry, AGENT_CLASS_MAP (빈 상태)
- `tests/test_core/test_message.py`, `tests/test_core/test_registry.py`

### Out of Scope
- 실제 Agent 클래스 등록 (F08~F11에서 AGENT_CLASS_MAP 업데이트)
- 메시지 큐/브로커 (단순 동기적 전달)
