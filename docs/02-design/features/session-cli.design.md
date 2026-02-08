# [Design] session-cli — 세션 관리 + CLI

- **Feature**: F06 session-cli
- **Phase**: Design
- **Date**: 2026-02-08

---

## 1. session.py — SessionManager

### 1.1 클래스 설계

```python
class SessionError(Exception): ...
class SessionNotStartedError(SessionError): ...

class SessionManager:
    """세션 라이프사이클 관리.

    Attributes:
        config: MatSciConfig 인스턴스
        llm: BaseLLMProvider 인스턴스
        working: WorkingMemory 인스턴스
        session_mem: SessionMemory 인스턴스
        longterm: LongTermMemory 인스턴스
        card_manager: ResearchCardManager 인스턴스
        registry: AgentRegistry 인스턴스
        is_active: 세션 활성 여부
        start_time: 세션 시작 시각
        turn_count: 대화 턴 수
    """

    def __init__(self, config_path: str = "matsci-builder.yaml") -> None: ...

    async def startup(self) -> "SessionManager":
        """세션 시작: Config → LLM → Memory → Agents → Restore."""

    async def shutdown(self) -> None:
        """세션 종료: Flush → Save → Summary → Persist → Close."""

    async def handle_command(self, command: str) -> str:
        """내장 명령어 처리 (/status, /cards, /help)."""

    def get_status(self) -> dict[str, Any]:
        """현재 세션 상태 반환."""

    async def __aenter__(self) -> "SessionManager": ...
    async def __aexit__(self, *args) -> None: ...
```

### 1.2 startup() 흐름

1. ConfigLoader.load(config_path) → MatSciConfig
2. LLMProviderFactory.create(config.llm) → BaseLLMProvider
3. WorkingMemory(config.memory.working_max_size) 초기화
4. SessionMemory(config.memory.research_cards.db_path) → init_db()
5. LongTermMemory(config.memory.vector_store.persist_dir) → init()
6. ResearchCardManager(session_mem) 생성
7. AgentRegistry(config).build_all(llm, working) 빌드
8. 활성 Research Card 복원 로그
9. is_active = True, start_time 기록

### 1.3 shutdown() 흐름

1. is_active = False
2. Working Memory → Session Memory flush
3. 활성 Research Card 저장
4. 세션 요약 생성 + 저장 (SessionSummary)
5. Config 저장 (ConfigLoader.save)
6. LongTermMemory persist
7. SessionMemory close

### 1.4 handle_command()

| Command | Action |
|---------|--------|
| /status | get_status() 결과 포맷팅 |
| /cards | 활성 Research Card 목록 |
| /help | 명령어 도움말 |
| unknown | "알 수 없는 명령어" 반환 |

---

## 2. main.py — CLI

### 2.1 typer app

```python
import typer
app = typer.Typer(name="matsci-builder", help="Materials Science Research Agent Builder")

@app.command()
def init(...): """환경 감지 + 설정 파일 생성"""

@app.command()
def run(...): """대화형 연구 세션 시작"""

@app.command()
def status(...): """현재 Research Card 상태"""

@app.command()
def config_cmd(...): """설정 파일 내용 표시"""

@app.command()
def version(): """버전 표시"""
```

### 2.2 run 명령

```python
@app.command()
def run(config_path: str = "matsci-builder.yaml", verbose: bool = False):
    async def _run():
        async with SessionManager(config_path) as session:
            console.print("[green]세션이 시작되었습니다.[/]")
            # 대화 루프는 F08에서 PM Agent 연동 시 완성
    asyncio.run(_run())
```

---

## 3. init_wizard.py — InitWizard

### 3.1 클래스 설계

```python
class InitWizard:
    """대화형 init 위자드."""

    def __init__(self) -> None: ...

    async def run(self) -> MatSciConfig:
        """전체 init 플로우: detect → display → configure → generate."""

    async def detect_environment(self) -> dict[str, ToolDetectionResult]:
        """EnvironmentDetector로 환경 감지."""

    def display_results(self, results: dict) -> None:
        """Rich Table로 감지 결과 표시."""

    def prompt_project_name(self) -> str:
        """프로젝트 이름 입력."""

    def prompt_llm_provider(self) -> LLMConfig:
        """LLM 제공자 선택."""

    def generate_config(self, project_name, llm, results) -> MatSciConfig:
        """감지 결과 + 사용자 입력으로 MatSciConfig 생성."""

    def save_config(self, config: MatSciConfig, path: str) -> None:
        """matsci-builder.yaml 저장."""
```

---

## 4. 공개 API (__init__.py)

### cli/__init__.py

```python
from .init_wizard import InitWizard
from .main import app
```

### core/__init__.py 추가

```python
from .session import SessionError, SessionManager, SessionNotStartedError
```

---

## 5. 테스트 설계

### test_session.py (10 tests)
| Test | Description |
|------|-------------|
| test_init_default_path | 기본 config_path |
| test_startup_creates_components | startup 후 모든 컴포넌트 생성 |
| test_startup_is_active | startup 후 is_active=True |
| test_shutdown_flushes | shutdown 시 flush 호출 |
| test_shutdown_closes_db | shutdown 시 DB close |
| test_shutdown_is_inactive | shutdown 후 is_active=False |
| test_context_manager | async with 지원 |
| test_handle_command_status | /status 명령 |
| test_handle_command_help | /help 명령 |
| test_handle_command_unknown | 알 수 없는 명령 |

### test_main.py (5 tests)
| Test | Description |
|------|-------------|
| test_app_exists | app 인스턴스 존재 |
| test_version_command | version 출력 |
| test_init_command_exists | init 명령 등록 |
| test_run_command_exists | run 명령 등록 |
| test_status_command_exists | status 명령 등록 |

### test_init_wizard.py (6 tests)
| Test | Description |
|------|-------------|
| test_wizard_init | InitWizard 생성 |
| test_detect_environment | 환경 감지 호출 |
| test_display_results | Rich Table 출력 |
| test_generate_config | Config 생성 |
| test_generate_config_with_agents | Agent 추천 반영 |
| test_save_config | YAML 저장 |

---

## 6. 파일 크기 예상

| File | Lines |
|------|-------|
| session.py | ~200 |
| main.py | ~120 |
| init_wizard.py | ~180 |
| test_session.py | ~200 |
| test_main.py | ~80 |
| test_init_wizard.py | ~120 |
