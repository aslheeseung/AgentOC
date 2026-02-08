# [Design] message-registry (F04)

- **Feature**: F04 message-registry
- **Date**: 2026-02-08
- **Source Files**: `core/message.py`, `core/registry.py`
- **Test Files**: `tests/test_core/test_message.py`, `tests/test_core/test_registry.py`

---

## 1. message.py

### 1.1 MessageStatus Enum

```python
class MessageStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_HUMAN = "needs_human"
```

### 1.2 AgentMessage Dataclass

```python
@dataclass
class AgentMessage:
    """Agent 간 통신 메시지.

    Attributes:
        sender: 발신 Agent 이름
        receiver: 수신 Agent 이름
        action: 요청 행동
        payload: 파라미터 dict
        id: 고유 ID (auto UUID)
        timestamp: 생성 시각 (auto now)
        status: 메시지 상태 (auto PENDING)
        result: 실행 결과
        artifacts: 생성된 파일 경로
        error: 에러 메시지
        parent_id: 부모 메시지 ID
        research_card_id: 관련 Research Card ID
    """
    # Required
    sender: str
    receiver: str
    action: str
    payload: dict[str, Any]

    # Auto
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    status: MessageStatus = MessageStatus.PENDING

    # Result (후에 채워짐)
    result: Any = None
    artifacts: list[str] = field(default_factory=list)
    error: str | None = None

    # Tracking
    parent_id: str | None = None
    research_card_id: str | None = None

    def create_reply(self, sender: str, result: Any = None,
                     artifacts: list[str] | None = None) -> AgentMessage:
        """이 메시지에 대한 응답 메시지를 생성한다."""

    def mark_completed(self, result: Any = None,
                       artifacts: list[str] | None = None) -> None:
        """메시지를 완료 상태로 변경."""

    def mark_failed(self, error: str) -> None:
        """메시지를 실패 상태로 변경."""

    def mark_in_progress(self) -> None:
        """메시지를 진행중 상태로 변경."""
```

---

## 2. registry.py

### 2.1 Error Classes

```python
class RegistryError(Exception):
    """레지스트리 에러 기본 클래스."""

class AgentNotFoundError(RegistryError):
    """Agent를 찾을 수 없음."""
```

### 2.2 AGENT_CLASS_MAP

```python
AGENT_CLASS_MAP: dict[str, type[BaseAgent]] = {}
# F08~F11에서 Agent 클래스 구현 시 등록
```

### 2.3 AgentRegistry Class

```python
class AgentRegistry:
    """Config 기반 Agent 중앙 레지스트리."""

    def __init__(self, config: MatSciConfig) -> None:
        self.config = config
        self._agents: dict[str, BaseAgent] = {}
        self._logger = structlog.get_logger().bind(component="agent_registry")

    def build_all(self, llm: BaseLLMProvider,
                  memory: Any = None) -> None:
        """Config의 agents 섹션 기반 전체 Agent 빌드."""

    def register(self, name: str, agent: BaseAgent) -> None:
        """런타임에 Agent를 등록한다."""

    def get(self, name: str) -> BaseAgent:
        """Agent 조회. 없으면 AgentNotFoundError."""

    def has(self, name: str) -> bool:
        """Agent 존재 여부."""

    def list_available(self) -> list[dict[str, Any]]:
        """전체 Agent capabilities 목록."""

    def list_names(self) -> list[str]:
        """등록된 Agent 이름 목록."""
```

---

## 3. __init__.py 업데이트

```python
# 추가 exports
from .message import AgentMessage, MessageStatus
from .registry import (
    AGENT_CLASS_MAP,
    AgentNotFoundError,
    AgentRegistry,
    RegistryError,
)
```

---

## 4. Test Specifications

### test_message.py (10개)

| # | Test Name | Description |
|---|-----------|-------------|
| 1 | test_message_creation | 필수 필드로 생성 |
| 2 | test_message_auto_fields | id, timestamp, status 자동 생성 |
| 3 | test_message_status_enum | MessageStatus 값 확인 |
| 4 | test_create_reply | create_reply()로 응답 메시지 생성 |
| 5 | test_mark_completed | mark_completed() 상태 변경 |
| 6 | test_mark_failed | mark_failed() 상태 + 에러 메시지 |
| 7 | test_mark_in_progress | mark_in_progress() 상태 변경 |
| 8 | test_message_with_parent | parent_id 설정 |
| 9 | test_message_with_research_card | research_card_id 설정 |
| 10 | test_message_unique_ids | 두 메시지의 id가 다름 |

### test_registry.py (9개)

| # | Test Name | Description |
|---|-----------|-------------|
| 1 | test_registry_creation | AgentRegistry 생성 |
| 2 | test_register_agent | register()로 Agent 등록 |
| 3 | test_get_agent | get()으로 조회 |
| 4 | test_get_not_found | 없는 Agent 조회 시 AgentNotFoundError |
| 5 | test_has | has() 존재 확인 |
| 6 | test_list_available | list_available() capabilities |
| 7 | test_list_names | list_names() 이름 목록 |
| 8 | test_build_all_empty_map | AGENT_CLASS_MAP 비어있을 때 |
| 9 | test_build_all_with_agents | AGENT_CLASS_MAP에 Agent 있을 때 |

---

## 5. Design Checklist (Gap Analysis 기준)

### message.py (9개 항목)
- MessageStatus enum (5 values)
- AgentMessage dataclass (12 fields)
- create_reply() method
- mark_completed() method
- mark_failed() method
- mark_in_progress() method

### registry.py (10개 항목)
- RegistryError
- AgentNotFoundError
- AGENT_CLASS_MAP dict
- AgentRegistry.__init__
- AgentRegistry.build_all
- AgentRegistry.register
- AgentRegistry.get
- AgentRegistry.has
- AgentRegistry.list_available
- AgentRegistry.list_names

### __init__.py (6개 추가 export)

### test_message.py (10개), test_registry.py (9개)
