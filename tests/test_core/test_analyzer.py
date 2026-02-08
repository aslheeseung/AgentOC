"""core/analyzer.py 테스트."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from matsci_builder.core.analyzer import AgentAnalyzer, AnalyzerError
from matsci_builder.core.analyzer_models import ValidationSeverity


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────


@pytest.fixture
def analyzer() -> AgentAnalyzer:
    return AgentAnalyzer()


@pytest.fixture
def basic_agent_source() -> str:
    """기본 에이전트 소스 코드."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent
        from matsci_builder.core.llm_provider import ToolDefinition

        class SampleAgent(BaseAgent):
            name: str = "sample"
            description: str = "A sample agent"
            category: str = "simulation"

            def _register_tools(self) -> None:
                self.register_tool(ToolDefinition(
                    name="do_stuff",
                    description="Does stuff",
                    parameters={"type": "object", "properties": {}},
                ))

            async def execute(self, action: str, payload: dict) -> dict:
                if action == "do_stuff":
                    return await self.do_stuff(payload)
                return {"error": f"Unknown action: {action}"}

            async def do_stuff(self, payload: dict) -> dict:
                return {"status": "done"}
    ''')


@pytest.fixture
def agent_no_name_source() -> str:
    """name 속성 없는 에이전트."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class NoNameAgent(BaseAgent):
            description: str = "Missing name"
            category: str = "core"

            def _register_tools(self) -> None:
                pass

            async def execute(self, action: str, payload: dict) -> dict:
                return {}
    ''')


@pytest.fixture
def agent_no_execute_source() -> str:
    """execute 없는 에이전트."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class NoExecuteAgent(BaseAgent):
            name: str = "no_execute"
            description: str = "No execute"
            category: str = "ml"

            def _register_tools(self) -> None:
                pass
    ''')


@pytest.fixture
def multi_class_source() -> str:
    """파일 내 여러 클래스."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class AlphaAgent(BaseAgent):
            name: str = "alpha"
            description: str = "Alpha agent"
            category: str = "data"

            def _register_tools(self) -> None:
                pass

            async def execute(self, action: str, payload: dict) -> dict:
                return {}

        class BetaAgent(BaseAgent):
            name: str = "beta"
            description: str = "Beta agent"
            category: str = "analysis"

            def _register_tools(self) -> None:
                pass

            async def execute(self, action: str, payload: dict) -> dict:
                return {}
    ''')


@pytest.fixture
def no_agent_source() -> str:
    """에이전트 없는 유틸리티 파일."""
    return textwrap.dedent('''\
        class Helper:
            def do_something(self):
                pass

        def utility_function():
            return 42
    ''')


@pytest.fixture
def abstract_agent_source() -> str:
    """추상 에이전트 (비공개 클래스)."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class _BaseSimAgent(BaseAgent):
            """내부 추상 클래스."""
            category: str = "simulation"

            def _register_tools(self) -> None:
                pass

        class ConcreteAgent(BaseAgent):
            name: str = "concrete"
            description: str = "Concrete"
            category: str = "simulation"

            def _register_tools(self) -> None:
                pass

            async def execute(self, action: str, payload: dict) -> dict:
                return {}
    ''')


@pytest.fixture
def invalid_category_source() -> str:
    """잘못된 category 값."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class BadCatAgent(BaseAgent):
            name: str = "bad_cat"
            description: str = "Bad category"
            category: str = "nonexistent"

            def _register_tools(self) -> None:
                pass

            async def execute(self, action: str, payload: dict) -> dict:
                return {}
    ''')


@pytest.fixture
def sync_execute_source() -> str:
    """execute()가 async가 아닌 에이전트."""
    return textwrap.dedent('''\
        from matsci_builder.core.base_agent import BaseAgent

        class SyncAgent(BaseAgent):
            name: str = "sync_agent"
            description: str = "Sync execute"
            category: str = "core"

            def _register_tools(self) -> None:
                pass

            def execute(self, action: str, payload: dict) -> dict:
                return {}
    ''')


def _write_source(tmp_path: Path, filename: str, source: str) -> Path:
    """소스를 임시 파일에 쓰고 경로를 반환한다."""
    file = tmp_path / filename
    file.write_text(source, encoding="utf-8")
    return file


# ──────────────────────────────────────────────
# analyze_file 테스트
# ──────────────────────────────────────────────


class TestAnalyzeFile:
    """analyze_file() 테스트."""

    def test_basic_agent(
        self, analyzer: AgentAnalyzer, tmp_path: Path, basic_agent_source: str,
    ) -> None:
        """기본 에이전트 분석."""
        f = _write_source(tmp_path, "sample_agent.py", basic_agent_source)
        agents = analyzer.analyze_file(f)
        assert len(agents) == 1
        a = agents[0]
        assert a.class_name == "SampleAgent"
        assert a.name == "sample"
        assert a.description == "A sample agent"
        assert a.category == "simulation"
        assert "BaseAgent" in a.base_classes

    def test_tool_extraction(
        self, analyzer: AgentAnalyzer, tmp_path: Path, basic_agent_source: str,
    ) -> None:
        """도구 추출."""
        f = _write_source(tmp_path, "agent.py", basic_agent_source)
        agents = analyzer.analyze_file(f)
        a = agents[0]
        assert len(a.tools) == 1
        assert a.tools[0].name == "do_stuff"
        assert a.tools[0].description == "Does stuff"

    def test_action_extraction(
        self, analyzer: AgentAnalyzer, tmp_path: Path, basic_agent_source: str,
    ) -> None:
        """액션 추출."""
        f = _write_source(tmp_path, "agent.py", basic_agent_source)
        agents = analyzer.analyze_file(f)
        a = agents[0]
        assert len(a.actions) == 1
        assert a.actions[0].action_name == "do_stuff"
        assert a.actions[0].handler_method == "do_stuff"

    def test_multi_class(
        self, analyzer: AgentAnalyzer, tmp_path: Path, multi_class_source: str,
    ) -> None:
        """다중 클래스 파일."""
        f = _write_source(tmp_path, "multi.py", multi_class_source)
        agents = analyzer.analyze_file(f)
        assert len(agents) == 2
        names = {a.class_name for a in agents}
        assert names == {"AlphaAgent", "BetaAgent"}

    def test_no_agent_file(
        self, analyzer: AgentAnalyzer, tmp_path: Path, no_agent_source: str,
    ) -> None:
        """에이전트 없는 파일."""
        f = _write_source(tmp_path, "utils.py", no_agent_source)
        agents = analyzer.analyze_file(f)
        assert len(agents) == 0

    def test_private_class_skipped(
        self, analyzer: AgentAnalyzer, tmp_path: Path, abstract_agent_source: str,
    ) -> None:
        """_로 시작하는 비공개 클래스는 스킵."""
        f = _write_source(tmp_path, "abstract.py", abstract_agent_source)
        agents = analyzer.analyze_file(f)
        assert len(agents) == 1
        assert agents[0].class_name == "ConcreteAgent"

    def test_file_not_found(self, analyzer: AgentAnalyzer) -> None:
        """존재하지 않는 파일."""
        with pytest.raises(AnalyzerError, match="파일이 없습니다"):
            analyzer.analyze_file("/nonexistent/path.py")

    def test_method_extraction(
        self, analyzer: AgentAnalyzer, tmp_path: Path, basic_agent_source: str,
    ) -> None:
        """메서드 시그니처 추출."""
        f = _write_source(tmp_path, "agent.py", basic_agent_source)
        agents = analyzer.analyze_file(f)
        a = agents[0]
        method_names = {m.name for m in a.methods}
        assert "_register_tools" in method_names
        assert "execute" in method_names
        assert "do_stuff" in method_names

        execute = next(m for m in a.methods if m.name == "execute")
        assert execute.is_async is True

        register = next(m for m in a.methods if m.name == "_register_tools")
        assert register.is_async is False


# ──────────────────────────────────────────────
# scan_directory 테스트
# ──────────────────────────────────────────────


class TestScanDirectory:
    """scan_directory() 테스트."""

    def test_scan(
        self, analyzer: AgentAnalyzer, tmp_path: Path,
        basic_agent_source: str, multi_class_source: str,
    ) -> None:
        """디렉토리 스캔."""
        _write_source(tmp_path, "agent_a.py", basic_agent_source)
        sub = tmp_path / "sub"
        sub.mkdir()
        _write_source(sub, "agent_b.py", multi_class_source)
        # __init__.py 는 스킵됨
        (tmp_path / "__init__.py").write_text("", encoding="utf-8")

        agents = analyzer.scan_directory(tmp_path, recursive=True)
        assert len(agents) == 3  # SampleAgent + AlphaAgent + BetaAgent

    def test_not_a_directory(self, analyzer: AgentAnalyzer, tmp_path: Path) -> None:
        """디렉토리가 아닌 경로."""
        f = tmp_path / "file.py"
        f.write_text("x = 1", encoding="utf-8")
        with pytest.raises(AnalyzerError, match="디렉토리가 아닙니다"):
            analyzer.scan_directory(f)


# ──────────────────────────────────────────────
# validate 테스트
# ──────────────────────────────────────────────


class TestValidate:
    """validate_agent() 테스트."""

    def test_valid_agent(
        self, analyzer: AgentAnalyzer, tmp_path: Path, basic_agent_source: str,
    ) -> None:
        """정상 에이전트 검증."""
        f = _write_source(tmp_path, "agent.py", basic_agent_source)
        agents = analyzer.analyze_file(f)
        result = analyzer.validate_agent(agents[0])
        assert result.valid is True
        # ERROR 이슈가 없어야 함
        errors = [
            i for i in result.issues
            if i.severity == ValidationSeverity.ERROR
        ]
        assert len(errors) == 0

    def test_missing_name(
        self, analyzer: AgentAnalyzer, tmp_path: Path, agent_no_name_source: str,
    ) -> None:
        """name 누락 검증."""
        f = _write_source(tmp_path, "agent.py", agent_no_name_source)
        agents = analyzer.analyze_file(f)
        result = analyzer.validate_agent(agents[0])
        assert result.valid is False
        codes = {i.code for i in result.issues}
        assert "MISSING_NAME" in codes

    def test_missing_execute(
        self, analyzer: AgentAnalyzer, tmp_path: Path, agent_no_execute_source: str,
    ) -> None:
        """execute 누락 검증."""
        f = _write_source(tmp_path, "agent.py", agent_no_execute_source)
        agents = analyzer.analyze_file(f)
        result = analyzer.validate_agent(agents[0])
        assert result.valid is False
        codes = {i.code for i in result.issues}
        assert "NO_EXECUTE" in codes

    def test_invalid_category(
        self, analyzer: AgentAnalyzer, tmp_path: Path, invalid_category_source: str,
    ) -> None:
        """잘못된 category 검증."""
        f = _write_source(tmp_path, "agent.py", invalid_category_source)
        agents = analyzer.analyze_file(f)
        result = analyzer.validate_agent(agents[0])
        assert result.valid is False
        codes = {i.code for i in result.issues}
        assert "INVALID_CATEGORY" in codes

    def test_execute_not_async(
        self, analyzer: AgentAnalyzer, tmp_path: Path, sync_execute_source: str,
    ) -> None:
        """execute()가 async가 아닌 경우 검증."""
        f = _write_source(tmp_path, "agent.py", sync_execute_source)
        agents = analyzer.analyze_file(f)
        result = analyzer.validate_agent(agents[0])
        assert result.valid is False
        codes = {i.code for i in result.issues}
        assert "EXECUTE_NOT_ASYNC" in codes
