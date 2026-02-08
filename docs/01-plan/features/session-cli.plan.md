# [Plan] session-cli — 세션 관리 + CLI

- **Feature**: F06 session-cli
- **Phase**: Plan
- **Date**: 2026-02-08
- **Dependencies**: F01 config-system, F02 core-agent, F03 tool-system, F04 message-registry, F05 memory-system

---

## 1. 목표

SessionManager(세션 시작/종료 라이프사이클)와 typer CLI, init_wizard를 구현한다.

## 2. 모듈 목록

| Module | Path | Description |
|--------|------|-------------|
| session.py | `src/matsci_builder/core/session.py` | SessionManager 클래스 |
| main.py | `src/matsci_builder/cli/main.py` | typer 기반 CLI app |
| init_wizard.py | `src/matsci_builder/cli/init_wizard.py` | matsci-builder init 대화형 위자드 |

## 3. 기능 요구사항 (FR)

### session.py
| FR | 설명 |
|----|------|
| FR-01 | SessionManager.startup(): Config 로드 → LLM 생성 → Memory 초기화 → AgentRegistry 빌드 → Research Card 복원 |
| FR-02 | SessionManager.shutdown(): Working Memory flush → Card 저장 → 세션 요약 → Config 저장 → persist → close |
| FR-03 | SessionManager.handle_command(): /status, /cards, /help 등 내장 명령 처리 |
| FR-04 | SessionManager context manager (async with) 지원 |
| FR-05 | 세션 시작 시각, 턴 카운트, is_active 상태 추적 |

### main.py
| FR | 설명 |
|----|------|
| FR-06 | typer app 정의: matsci-builder 엔트리 포인트 |
| FR-07 | `init` 명령: init_wizard 호출 |
| FR-08 | `run` 명령: SessionManager 세션 시작 |
| FR-09 | `status` 명령: 현재 Research Card 상태 표시 |
| FR-10 | `config` 명령: 설정 파일 내용 표시 |
| FR-11 | `version` 명령: 버전 표시 |

### init_wizard.py
| FR | 설명 |
|----|------|
| FR-12 | InitWizard 클래스: 전체 init 플로우 관리 |
| FR-13 | 환경 감지 실행 + Rich Table 결과 표시 |
| FR-14 | 대화형 설정 (프로젝트명, LLM 제공자 등) |
| FR-15 | Agent 자동 추천 + 커스텀 선택 |
| FR-16 | matsci-builder.yaml 생성 + 확인 메시지 |

## 4. 의존 모듈

- config/: ConfigLoader, MatSciConfig, EnvironmentDetector
- core/: BaseLLMProvider, LLMProviderFactory, AgentRegistry, BaseAgent
- memory/: WorkingMemory, SessionMemory, LongTermMemory, ResearchCardManager

## 5. 테스트 범위

- test_session.py: startup/shutdown/context_manager/handle_command (10+)
- test_main.py: CLI 명령 smoke test (5+)
- test_init_wizard.py: wizard 플로우 테스트 (5+)
