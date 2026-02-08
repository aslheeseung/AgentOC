# [Design] tool-system (F03)

- **Feature**: F03 tool-system
- **Date**: 2026-02-08
- **Source Files**: `src/matsci_builder/core/tools.py`
- **Test Files**: `tests/test_core/test_tools.py`

---

## 1. Class Diagram

```
ToolDefinition (from llm_provider.py)
    name: str
    description: str
    parameters: dict[str, Any]

ToolResult
    success: bool
    data: Any
    error: str | None
    artifacts: list[str]

ToolWrapper
    name: str
    description: str
    category: str
    func: Callable
    is_async: bool
    definition: ToolDefinition

    async execute(**kwargs) -> ToolResult

ToolRegistry
    _tools: dict[str, ToolWrapper]
    _logger: BoundLogger

    register(wrapper: ToolWrapper) -> None
    get(name: str) -> ToolWrapper
    list() -> list[ToolWrapper]
    list_definitions() -> list[ToolDefinition]
    remove(name: str) -> bool
    has(name: str) -> bool
    async execute(name: str, arguments: dict) -> ToolResult

@tool(name, description, category) -> decorator
    Converts a function to ToolWrapper and returns it
```

---

## 2. Data Classes

### 2.1 ToolResult

```python
@dataclass
class ToolResult:
    """도구 실행 결과."""
    success: bool
    data: Any = None
    error: str | None = None
    artifacts: list[str] = field(default_factory=list)
```

### 2.2 ToolWrapper

```python
@dataclass
class ToolWrapper:
    """@tool 데코레이터로 감싼 도구."""
    name: str
    description: str
    category: str
    func: Callable[..., Any]
    is_async: bool
    definition: ToolDefinition

    async def execute(self, **kwargs: Any) -> ToolResult:
        """도구 실행. sync 함수는 asyncio.to_thread로 래핑."""
```

---

## 3. ToolRegistry Class

```python
class ToolRegistry:
    """도구 중앙 레지스트리."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolWrapper] = {}
        self._logger = structlog.get_logger().bind(component="tool_registry")

    def register(self, wrapper: ToolWrapper) -> None:
        """도구 등록. 이미 존재하면 덮어쓰기."""

    def get(self, name: str) -> ToolWrapper:
        """이름으로 도구 조회. 없으면 ToolNotFoundError."""

    def list(self) -> list[ToolWrapper]:
        """등록된 모든 도구 목록."""

    def list_definitions(self) -> list[ToolDefinition]:
        """ToolDefinition 목록 (LLM에 전달용)."""

    def remove(self, name: str) -> bool:
        """도구 삭제. 있었으면 True, 없었으면 False."""

    def has(self, name: str) -> bool:
        """도구 존재 여부."""

    async def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """이름과 인자로 도구 실행."""
```

---

## 4. @tool Decorator

```python
def tool(
    name: str | None = None,
    description: str | None = None,
    category: str = "general",
) -> Callable:
    """Python 함수를 ToolWrapper로 변환하는 데코레이터.

    Args:
        name: 도구 이름 (기본: 함수명)
        description: 설명 (기본: docstring 첫 줄)
        category: 카테고리 (기본: "general")

    Returns:
        ToolWrapper 인스턴스

    Usage:
        @tool(name="search_papers", description="논문 검색", category="data")
        async def search_papers(query: str, max_results: int = 10) -> list[dict]:
            ...
    """
```

### 파라미터 스키마 추출 (`_extract_parameters`)

```python
def _extract_parameters(func: Callable) -> dict[str, Any]:
    """함수 시그니처에서 JSON Schema를 추출한다.

    지원 타입: str, int, float, bool, list, dict, Optional[T]
    """
```

**타입 매핑:**
| Python Type | JSON Schema |
|-------------|-------------|
| str | {"type": "string"} |
| int | {"type": "integer"} |
| float | {"type": "number"} |
| bool | {"type": "boolean"} |
| list | {"type": "array"} |
| dict | {"type": "object"} |
| Optional[T] | T의 스키마 (required에서 제외) |

---

## 5. Error Classes

```python
class ToolError(Exception):
    """도구 관련 에러 기본 클래스."""

class ToolNotFoundError(ToolError):
    """도구가 레지스트리에 없음."""

class ToolExecutionError(ToolError):
    """도구 실행 중 에러."""
```

---

## 6. __init__.py 업데이트

`core/__init__.py`에 추가할 exports:

```python
from .tools import (
    ToolError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolRegistry,
    ToolResult,
    ToolWrapper,
    tool,
)
```

---

## 7. Test Specifications

### test_tools.py

| # | Test Name | Description |
|---|-----------|-------------|
| 1 | test_tool_decorator_sync | @tool로 sync 함수 변환 |
| 2 | test_tool_decorator_async | @tool로 async 함수 변환 |
| 3 | test_tool_decorator_custom_name | name= 인자로 커스텀 이름 |
| 4 | test_tool_decorator_docstring_description | docstring에서 description 추출 |
| 5 | test_tool_decorator_category | category 설정 확인 |
| 6 | test_extract_parameters_basic | str, int, float, bool 타입 추출 |
| 7 | test_extract_parameters_optional | Optional[T] 처리 (required 제외) |
| 8 | test_extract_parameters_default | 기본값이 있는 파라미터 처리 |
| 9 | test_registry_register_and_get | 도구 등록 + 조회 |
| 10 | test_registry_list | 등록된 도구 목록 |
| 11 | test_registry_list_definitions | ToolDefinition 목록 반환 |
| 12 | test_registry_remove | 도구 삭제 |
| 13 | test_registry_has | 존재 여부 확인 |
| 14 | test_registry_get_not_found | 없는 도구 조회 시 ToolNotFoundError |
| 15 | test_registry_execute_sync | sync 도구 실행 |
| 16 | test_registry_execute_async | async 도구 실행 |
| 17 | test_registry_execute_error | 도구 실행 중 예외 → ToolResult.success=False |
| 18 | test_tool_result_defaults | ToolResult 기본값 확인 |
| 19 | test_tool_definition_compatibility | ToolWrapper.definition이 ToolDefinition 호환 |

---

## 8. Design Checklist (Gap Analysis 기준)

### tools.py (예상 25개 항목)
- 3 data classes: ToolResult, ToolWrapper, (ToolDefinition은 import)
- 3 error classes: ToolError, ToolNotFoundError, ToolExecutionError
- 1 decorator function: tool()
- 1 helper function: _extract_parameters()
- 8 ToolRegistry methods: __init__, register, get, list, list_definitions, remove, has, execute
- 1 ToolWrapper method: execute

### __init__.py (7개 추가 export)

### test_tools.py (19개 테스트)
