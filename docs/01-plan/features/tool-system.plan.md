# [Plan] tool-system (F03)

- **Feature**: F03 tool-system
- **Date**: 2026-02-08
- **Dependencies**: F02 core-agent (completed, 100%)

---

## 1. Overview

Agent가 외부 기능(시뮬레이션 실행, 데이터 검색, 파일 파싱 등)을 **도구(Tool)** 로 등록하고, LLM이 호출할 수 있도록 하는 시스템.

- `@tool` 데코레이터로 Python 함수를 도구로 변환
- `ToolRegistry`로 도구를 중앙 관리
- 도구 실행 결과를 표준화된 `ToolResult`로 반환

---

## 2. Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| FR-01 | @tool 데코레이터 | Python 함수를 ToolDefinition으로 변환. 함수 시그니처에서 파라미터 스키마 자동 추출 |
| FR-02 | ToolRegistry 클래스 | 도구 등록/조회/목록/삭제를 관리하는 중앙 레지스트리 |
| FR-03 | ToolResult 데이터 클래스 | 도구 실행 결과 (success/error, data, artifacts) 표준화 |
| FR-04 | 동기/비동기 도구 지원 | sync 함수와 async 함수 모두 @tool로 래핑 가능 |
| FR-05 | 파라미터 스키마 자동 추출 | type hints에서 JSON Schema 자동 생성 (str, int, float, bool, list, dict, Optional) |
| FR-06 | 도구 실행 (execute) | ToolRegistry.execute(name, arguments)로 도구 호출 + ToolResult 반환 |
| FR-07 | 도구 카테고리 | 도구를 카테고리(simulation, data, ml 등)로 분류 |
| FR-08 | 도구 → ToolDefinition 변환 | F02의 ToolDefinition과 호환. LLM에 전달할 수 있는 형태 |
| FR-09 | 에러 처리 | 도구 실행 중 예외 발생 시 ToolResult.success=False + error 메시지 |
| FR-10 | structlog 로깅 | 도구 등록/실행/에러를 structlog로 기록 |

---

## 3. Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | 파일 300줄 이하 (tools.py) |
| NFR-02 | 100% type hints |
| NFR-03 | async/sync 양쪽 지원 |
| NFR-04 | Google docstring |
| NFR-05 | pytest 테스트 커버리지 |

---

## 4. Risks

| Risk | Mitigation |
|------|------------|
| type hints에서 JSON Schema 변환이 복잡할 수 있음 | 기본 타입(str, int, float, bool)과 Optional만 지원. 복잡한 타입은 dict로 fallback |
| async/sync 혼합 호출 | asyncio.iscoroutinefunction으로 분기 |
| ToolDefinition이 llm_provider.py에 이미 정의됨 | tools.py에서 import하여 재사용 |

---

## 5. Scope

### In Scope
- `core/tools.py`: @tool, ToolRegistry, ToolResult
- `tests/test_core/test_tools.py`: 단위 테스트

### Out of Scope
- LLM이 도구 호출 결과를 다시 처리하는 루프 (F08 core-agents에서 구현)
- BaseAgent와의 통합 (기존 BaseAgent._tools dict는 유지, F04+에서 ToolRegistry로 교체)
