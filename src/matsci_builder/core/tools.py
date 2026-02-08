"""도구 시스템: @tool 데코레이터와 ToolRegistry.

Python 함수를 LLM이 호출할 수 있는 도구로 변환하고,
중앙 레지스트리에서 관리한다.
"""

from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, get_args, get_origin

import structlog

from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()


# ──────────────────────────────────────────────
# Errors
# ──────────────────────────────────────────────


class ToolError(Exception):
    """도구 관련 에러 기본 클래스."""


class ToolNotFoundError(ToolError):
    """도구가 레지스트리에 없음."""


class ToolExecutionError(ToolError):
    """도구 실행 중 에러."""


# ──────────────────────────────────────────────
# Data Classes
# ──────────────────────────────────────────────


@dataclass
class ToolResult:
    """도구 실행 결과.

    Attributes:
        success: 성공 여부
        data: 결과 데이터
        error: 에러 메시지 (실패 시)
        artifacts: 생성된 파일 경로 목록
    """

    success: bool
    data: Any = None
    error: str | None = None
    artifacts: list[str] = field(default_factory=list)


@dataclass
class ToolWrapper:
    """@tool 데코레이터로 감싼 도구.

    Attributes:
        name: 도구 이름
        description: 도구 설명
        category: 카테고리 (simulation, data, ml 등)
        func: 원본 함수
        is_async: async 함수 여부
        definition: LLM에 전달할 ToolDefinition
    """

    name: str
    description: str
    category: str
    func: Callable[..., Any]
    is_async: bool
    definition: ToolDefinition

    async def execute(self, **kwargs: Any) -> ToolResult:
        """도구를 실행한다.

        Args:
            **kwargs: 도구 파라미터

        Returns:
            ToolResult
        """
        try:
            if self.is_async:
                result = await self.func(**kwargs)
            else:
                result = await asyncio.to_thread(self.func, **kwargs)
            return ToolResult(success=True, data=result)
        except Exception as e:
            return ToolResult(success=False, error=str(e))


# ──────────────────────────────────────────────
# Parameter Extraction
# ──────────────────────────────────────────────

_TYPE_MAP: dict[type, str] = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


def _extract_parameters(func: Callable[..., Any]) -> dict[str, Any]:
    """함수 시그니처에서 JSON Schema를 추출한다.

    지원 타입: str, int, float, bool, list, dict, Optional[T].
    인식할 수 없는 타입은 {"type": "string"}으로 fallback.

    Args:
        func: 분석할 함수

    Returns:
        JSON Schema dict (type=object, properties, required)
    """
    sig = inspect.signature(func)
    hints = {}
    try:
        hints = inspect.get_annotations(func, eval_str=True)
    except Exception:
        hints = getattr(func, "__annotations__", {})

    properties: dict[str, Any] = {}
    required: list[str] = []

    for param_name, param in sig.parameters.items():
        if param_name in ("self", "cls"):
            continue

        annotation = hints.get(param_name, inspect.Parameter.empty)
        has_default = param.default is not inspect.Parameter.empty
        is_optional = False

        # Optional[T] 처리: Union[T, None]
        origin = get_origin(annotation)
        if origin is type(None):
            continue
        args = get_args(annotation)
        if args and type(None) in args:
            is_optional = True
            # Optional[T]에서 T 추출
            non_none = [a for a in args if a is not type(None)]
            annotation = non_none[0] if non_none else str

        # 타입 매핑
        json_type = _TYPE_MAP.get(annotation, "string")
        properties[param_name] = {"type": json_type}

        if not has_default and not is_optional:
            required.append(param_name)

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        schema["required"] = required
    return schema


# ──────────────────────────────────────────────
# @tool Decorator
# ──────────────────────────────────────────────


def tool(
    name: str | None = None,
    description: str | None = None,
    category: str = "general",
) -> Callable[[Callable[..., Any]], ToolWrapper]:
    """Python 함수를 ToolWrapper로 변환하는 데코레이터.

    Args:
        name: 도구 이름 (기본: 함수명)
        description: 설명 (기본: docstring 첫 줄)
        category: 카테고리 (기본: "general")

    Returns:
        ToolWrapper 인스턴스를 반환하는 데코레이터

    Usage:
        @tool(name="search", description="검색", category="data")
        async def search(query: str, max_results: int = 10) -> list:
            ...
    """

    def decorator(func: Callable[..., Any]) -> ToolWrapper:
        tool_name = name or func.__name__
        tool_desc = description or ""
        if not tool_desc and func.__doc__:
            tool_desc = func.__doc__.strip().split("\n")[0]

        parameters = _extract_parameters(func)
        definition = ToolDefinition(
            name=tool_name,
            description=tool_desc,
            parameters=parameters,
        )

        return ToolWrapper(
            name=tool_name,
            description=tool_desc,
            category=category,
            func=func,
            is_async=asyncio.iscoroutinefunction(func),
            definition=definition,
        )

    return decorator


# ──────────────────────────────────────────────
# ToolRegistry
# ──────────────────────────────────────────────


class ToolRegistry:
    """도구 중앙 레지스트리.

    도구를 등록, 조회, 실행할 수 있다.
    """

    def __init__(self) -> None:
        """ToolRegistry를 초기화한다."""
        self._tools: dict[str, ToolWrapper] = {}
        self._logger = logger.bind(component="tool_registry")

    def register(self, wrapper: ToolWrapper) -> None:
        """도구를 등록한다. 이미 존재하면 덮어쓴다.

        Args:
            wrapper: 등록할 ToolWrapper
        """
        self._tools[wrapper.name] = wrapper
        self._logger.debug(
            "tool_registered",
            tool_name=wrapper.name,
            category=wrapper.category,
        )

    def get(self, name: str) -> ToolWrapper:
        """이름으로 도구를 조회한다.

        Args:
            name: 도구 이름

        Returns:
            ToolWrapper

        Raises:
            ToolNotFoundError: 도구가 없을 때
        """
        if name not in self._tools:
            raise ToolNotFoundError(f"도구를 찾을 수 없습니다: {name}")
        return self._tools[name]

    def list(self) -> list[ToolWrapper]:
        """등록된 모든 도구 목록을 반환한다.

        Returns:
            ToolWrapper 리스트
        """
        return list(self._tools.values())

    def list_definitions(self) -> list[ToolDefinition]:
        """LLM에 전달할 ToolDefinition 목록을 반환한다.

        Returns:
            ToolDefinition 리스트
        """
        return [w.definition for w in self._tools.values()]

    def remove(self, name: str) -> bool:
        """도구를 삭제한다.

        Args:
            name: 삭제할 도구 이름

        Returns:
            삭제했으면 True, 없었으면 False
        """
        if name in self._tools:
            del self._tools[name]
            self._logger.debug("tool_removed", tool_name=name)
            return True
        return False

    def has(self, name: str) -> bool:
        """도구 존재 여부를 확인한다.

        Args:
            name: 도구 이름

        Returns:
            존재하면 True
        """
        return name in self._tools

    async def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """도구를 실행한다.

        Args:
            name: 도구 이름
            arguments: 도구 파라미터

        Returns:
            ToolResult

        Raises:
            ToolNotFoundError: 도구가 없을 때
        """
        wrapper = self.get(name)
        self._logger.info("tool_execute_start", tool_name=name)
        result = await wrapper.execute(**arguments)
        if result.success:
            self._logger.info("tool_execute_success", tool_name=name)
        else:
            self._logger.warning(
                "tool_execute_failed", tool_name=name, error=result.error
            )
        return result
