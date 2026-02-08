"""core/tools.py 테스트."""

from typing import Optional

import pytest

from matsci_builder.core.llm_provider import ToolDefinition
from matsci_builder.core.tools import (
    ToolError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolRegistry,
    ToolResult,
    ToolWrapper,
    tool,
)


# ──────────────────────────────────────────────
# @tool Decorator Tests
# ──────────────────────────────────────────────


class TestToolDecorator:
    """@tool 데코레이터 테스트."""

    def test_tool_decorator_sync(self):
        """@tool로 sync 함수를 ToolWrapper로 변환."""

        @tool(name="add", description="두 수를 더한다")
        def add(a: int, b: int) -> int:
            return a + b

        assert isinstance(add, ToolWrapper)
        assert add.name == "add"
        assert add.is_async is False

    def test_tool_decorator_async(self):
        """@tool로 async 함수를 ToolWrapper로 변환."""

        @tool(name="fetch", description="데이터 조회")
        async def fetch(url: str) -> str:
            return f"fetched {url}"

        assert isinstance(fetch, ToolWrapper)
        assert fetch.name == "fetch"
        assert fetch.is_async is True

    def test_tool_decorator_custom_name(self):
        """name= 인자로 커스텀 이름 설정."""

        @tool(name="custom_name", description="test")
        def my_func(x: str) -> str:
            return x

        assert my_func.name == "custom_name"

    def test_tool_decorator_docstring_description(self):
        """docstring 첫 줄에서 description 추출."""

        @tool()
        def greet(name: str) -> str:
            """인사말을 생성한다."""
            return f"Hello {name}"

        assert greet.description == "인사말을 생성한다."

    def test_tool_decorator_category(self):
        """category 설정 확인."""

        @tool(name="sim", description="시뮬레이션", category="simulation")
        def run_sim(steps: int) -> dict:
            return {"steps": steps}

        assert run_sim.category == "simulation"

    def test_tool_decorator_default_name(self):
        """name 미지정 시 함수명 사용."""

        @tool(description="test")
        def my_function(x: int) -> int:
            return x

        assert my_function.name == "my_function"


# ──────────────────────────────────────────────
# Parameter Extraction Tests
# ──────────────────────────────────────────────


class TestParameterExtraction:
    """파라미터 스키마 추출 테스트."""

    def test_extract_parameters_basic(self):
        """str, int, float, bool 타입 추출."""

        @tool(name="test_basic", description="test")
        def func(a: str, b: int, c: float, d: bool) -> None:
            pass

        params = func.definition.parameters
        assert params["properties"]["a"]["type"] == "string"
        assert params["properties"]["b"]["type"] == "integer"
        assert params["properties"]["c"]["type"] == "number"
        assert params["properties"]["d"]["type"] == "boolean"
        assert set(params["required"]) == {"a", "b", "c", "d"}

    def test_extract_parameters_optional(self):
        """Optional[T] 처리 (required에서 제외)."""

        @tool(name="test_opt", description="test")
        def func(a: str, b: Optional[int] = None) -> None:
            pass

        params = func.definition.parameters
        assert "a" in params["properties"]
        assert "b" in params["properties"]
        assert params["properties"]["b"]["type"] == "integer"
        assert params.get("required", []) == ["a"]

    def test_extract_parameters_default(self):
        """기본값이 있는 파라미터는 required에서 제외."""

        @tool(name="test_def", description="test")
        def func(a: str, b: int = 10) -> None:
            pass

        params = func.definition.parameters
        assert params.get("required", []) == ["a"]


# ──────────────────────────────────────────────
# ToolRegistry Tests
# ──────────────────────────────────────────────


class TestToolRegistry:
    """ToolRegistry 테스트."""

    @pytest.fixture
    def registry(self) -> ToolRegistry:
        return ToolRegistry()

    @pytest.fixture
    def sample_tool(self) -> ToolWrapper:
        @tool(name="sample", description="샘플 도구", category="test")
        def sample_func(x: int) -> int:
            return x * 2

        return sample_func

    def test_registry_register_and_get(self, registry, sample_tool):
        """도구 등록 + 조회."""
        registry.register(sample_tool)
        result = registry.get("sample")
        assert result.name == "sample"
        assert result.category == "test"

    def test_registry_list(self, registry, sample_tool):
        """등록된 도구 목록."""
        registry.register(sample_tool)

        @tool(name="another", description="또 다른 도구")
        def another(y: str) -> str:
            return y

        registry.register(another)
        tools = registry.list()
        assert len(tools) == 2
        names = {t.name for t in tools}
        assert names == {"sample", "another"}

    def test_registry_list_definitions(self, registry, sample_tool):
        """ToolDefinition 목록 반환."""
        registry.register(sample_tool)
        defs = registry.list_definitions()
        assert len(defs) == 1
        assert isinstance(defs[0], ToolDefinition)
        assert defs[0].name == "sample"

    def test_registry_remove(self, registry, sample_tool):
        """도구 삭제."""
        registry.register(sample_tool)
        assert registry.remove("sample") is True
        assert registry.has("sample") is False
        assert registry.remove("sample") is False

    def test_registry_has(self, registry, sample_tool):
        """존재 여부 확인."""
        assert registry.has("sample") is False
        registry.register(sample_tool)
        assert registry.has("sample") is True

    def test_registry_get_not_found(self, registry):
        """없는 도구 조회 시 ToolNotFoundError."""
        with pytest.raises(ToolNotFoundError, match="nonexistent"):
            registry.get("nonexistent")

    async def test_registry_execute_sync(self, registry):
        """sync 도구 실행."""

        @tool(name="multiply", description="곱셈")
        def multiply(a: int, b: int) -> int:
            return a * b

        registry.register(multiply)
        result = await registry.execute("multiply", {"a": 3, "b": 4})
        assert result.success is True
        assert result.data == 12

    async def test_registry_execute_async(self, registry):
        """async 도구 실행."""

        @tool(name="async_add", description="비동기 덧셈")
        async def async_add(a: int, b: int) -> int:
            return a + b

        registry.register(async_add)
        result = await registry.execute("async_add", {"a": 5, "b": 7})
        assert result.success is True
        assert result.data == 12

    async def test_registry_execute_error(self, registry):
        """도구 실행 중 예외 → ToolResult.success=False."""

        @tool(name="fail", description="항상 실패")
        def fail_tool(x: int) -> int:
            raise ValueError("의도적 에러")

        registry.register(fail_tool)
        result = await registry.execute("fail", {"x": 1})
        assert result.success is False
        assert "의도적 에러" in result.error


# ──────────────────────────────────────────────
# ToolResult Tests
# ──────────────────────────────────────────────


class TestToolResult:
    """ToolResult 테스트."""

    def test_tool_result_defaults(self):
        """ToolResult 기본값 확인."""
        result = ToolResult(success=True)
        assert result.success is True
        assert result.data is None
        assert result.error is None
        assert result.artifacts == []

    def test_tool_result_with_values(self):
        """ToolResult 전체 값."""
        result = ToolResult(
            success=False,
            data={"key": "value"},
            error="something went wrong",
            artifacts=["/tmp/output.csv"],
        )
        assert result.success is False
        assert result.error == "something went wrong"
        assert len(result.artifacts) == 1


# ──────────────────────────────────────────────
# Compatibility Tests
# ──────────────────────────────────────────────


class TestCompatibility:
    """호환성 테스트."""

    def test_tool_definition_compatibility(self):
        """ToolWrapper.definition이 ToolDefinition과 호환."""

        @tool(name="compat", description="호환 테스트")
        def compat(query: str, limit: int = 10) -> list:
            return []

        assert isinstance(compat.definition, ToolDefinition)
        assert compat.definition.name == "compat"
        assert compat.definition.description == "호환 테스트"
        assert "query" in compat.definition.parameters["properties"]

    def test_error_hierarchy(self):
        """에러 상속 관계."""
        assert issubclass(ToolNotFoundError, ToolError)
        assert issubclass(ToolExecutionError, ToolError)
