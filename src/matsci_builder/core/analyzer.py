"""AST 기반 에이전트 코드 분석기.

Python 소스 파일을 AST로 파싱하여 BaseAgent 서브클래스의
메타데이터(name, description, category, tools, actions)를 자동 추출한다.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import structlog

from matsci_builder.core.analyzer_models import (
    VALID_CATEGORIES,
    ActionInfo,
    AgentInfo,
    MethodInfo,
    ParameterInfo,
    ToolInfo,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
)

logger = structlog.get_logger()


class AnalyzerError(Exception):
    """분석기 에러."""


class AgentAnalyzer:
    """AST 기반 에이전트 코드 분석기.

    Python 소스 파일에서 BaseAgent 서브클래스를 찾아
    메타데이터를 추출하고, 계약 준수 여부를 검증한다.
    """

    def __init__(self) -> None:
        self._logger = logger.bind(component="agent_analyzer")

    # ──────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────

    def scan_directory(
        self,
        path: str | Path,
        recursive: bool = True,
    ) -> list[AgentInfo]:
        """디렉토리에서 에이전트 소스 파일을 스캔한다.

        Args:
            path: 스캔할 디렉토리 경로
            recursive: True면 하위 디렉토리도 포함

        Returns:
            발견된 AgentInfo 리스트
        """
        dir_path = Path(path)
        if not dir_path.is_dir():
            raise AnalyzerError(f"디렉토리가 아닙니다: {dir_path}")

        pattern = "**/*.py" if recursive else "*.py"
        agents: list[AgentInfo] = []

        for py_file in sorted(dir_path.glob(pattern)):
            if py_file.name.startswith("_"):
                continue
            try:
                found = self.analyze_file(py_file)
                agents.extend(found)
            except AnalyzerError:
                self._logger.debug("analyze_skipped", file=str(py_file))

        self._logger.info(
            "scan_complete",
            directory=str(dir_path),
            agents_found=len(agents),
        )
        return agents

    def analyze_file(self, path: str | Path) -> list[AgentInfo]:
        """단일 파일을 AST 파싱하여 에이전트 정보를 추출한다.

        Args:
            path: Python 소스 파일 경로

        Returns:
            파일 내 발견된 AgentInfo 리스트
        """
        file_path = Path(path)
        if not file_path.exists():
            raise AnalyzerError(f"파일이 없습니다: {file_path}")

        source = file_path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(file_path))
        except SyntaxError as e:
            raise AnalyzerError(f"구문 오류: {file_path}: {e}") from e

        module_path = self._file_to_module(file_path)
        agent_nodes = self._find_agent_classes(tree)
        agents: list[AgentInfo] = []

        for node in agent_nodes:
            info = self._extract_agent_info(node, module_path, str(file_path))
            agents.append(info)

        return agents

    def validate_agent(self, info: AgentInfo) -> ValidationResult:
        """에이전트의 BaseAgent 계약 준수를 검증한다.

        Args:
            info: 검증할 AgentInfo

        Returns:
            ValidationResult
        """
        issues: list[ValidationIssue] = []

        # ERROR: name 속성 누락
        if not info.name:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="MISSING_NAME",
                message=f"{info.class_name}: name 속성이 없습니다",
            ))

        # ERROR: category 속성 누락
        if not info.category:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="MISSING_CATEGORY",
                message=f"{info.class_name}: category 속성이 없습니다",
            ))
        elif info.category not in VALID_CATEGORIES:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="INVALID_CATEGORY",
                message=(
                    f"{info.class_name}: category '{info.category}'가 "
                    f"유효하지 않습니다. 유효 값: {sorted(VALID_CATEGORIES)}"
                ),
            ))

        # ERROR: _register_tools 미구현
        method_names = {m.name for m in info.methods}
        if "_register_tools" not in method_names:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="NO_REGISTER_TOOLS",
                message=f"{info.class_name}: _register_tools() 메서드가 없습니다",
            ))

        # ERROR: execute 미구현
        if "execute" not in method_names:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="NO_EXECUTE",
                message=f"{info.class_name}: execute() 메서드가 없습니다",
            ))
        else:
            execute_method = next(m for m in info.methods if m.name == "execute")
            if not execute_method.is_async:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="EXECUTE_NOT_ASYNC",
                    message=f"{info.class_name}: execute()가 async가 아닙니다",
                ))

        # WARNING: description 누락
        if not info.description:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="MISSING_DESCRIPTION",
                message=f"{info.class_name}: description 속성이 없습니다",
            ))

        # WARNING: AGENT_CLASS_MAP 이름 충돌
        from matsci_builder.core.registry import AGENT_CLASS_MAP
        if info.name and info.name in AGENT_CLASS_MAP:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="NAME_COLLISION",
                message=(
                    f"{info.class_name}: name '{info.name}'이(가) "
                    f"이미 AGENT_CLASS_MAP에 등록되어 있습니다"
                ),
            ))

        # INFO: 도구 없음
        if not info.tools:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.INFO,
                code="NO_TOOLS",
                message=f"{info.class_name}: 등록된 도구가 없습니다",
            ))

        # INFO: 액션 없음
        if not info.actions:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.INFO,
                code="NO_ACTIONS",
                message=f"{info.class_name}: 액션 디스패치가 없습니다",
            ))

        has_errors = any(
            i.severity == ValidationSeverity.ERROR for i in issues
        )
        return ValidationResult(
            agent=info,
            valid=not has_errors,
            issues=issues,
        )

    def validate_all(
        self, agents: list[AgentInfo],
    ) -> list[ValidationResult]:
        """여러 에이전트를 일괄 검증한다.

        Args:
            agents: 검증할 AgentInfo 리스트

        Returns:
            ValidationResult 리스트
        """
        return [self.validate_agent(info) for info in agents]

    # ──────────────────────────────────────────
    # Internal AST extraction
    # ──────────────────────────────────────────

    def _find_agent_classes(self, tree: ast.Module) -> list[ast.ClassDef]:
        """BaseAgent 서브클래스 ClassDef 노드를 찾는다."""
        results: list[ast.ClassDef] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            # _로 시작하는 비공개 클래스 스킵
            if node.name.startswith("_"):
                continue
            # 상위 클래스에 BaseAgent 또는 *Agent가 있는지 확인
            if self._has_base_agent_parent(node):
                results.append(node)
        return results

    def _has_base_agent_parent(self, node: ast.ClassDef) -> bool:
        """클래스가 BaseAgent를 상속하는지 확인한다."""
        for base in node.bases:
            base_name = self._get_name(base)
            if base_name in ("BaseAgent",):
                return True
        return False

    def _extract_agent_info(
        self,
        node: ast.ClassDef,
        module_path: str,
        file_path: str,
    ) -> AgentInfo:
        """ClassDef에서 AgentInfo를 추출한다."""
        attrs = self._extract_class_attributes(node)
        tools = self._extract_tools(node)
        actions = self._extract_actions(node)
        methods = self._extract_methods(node)
        base_classes = [self._get_name(b) for b in node.bases]

        return AgentInfo(
            class_name=node.name,
            module_path=module_path,
            file_path=file_path,
            name=attrs.get("name", ""),
            description=attrs.get("description", ""),
            category=attrs.get("category", ""),
            tools=tools,
            actions=actions,
            methods=methods,
            base_classes=base_classes,
        )

    def _extract_class_attributes(
        self, node: ast.ClassDef,
    ) -> dict[str, str]:
        """클래스 속성에서 name, description, category를 추출한다.

        `name: str = "value"` 또는 `name = "value"` 패턴을 찾는다.
        """
        attrs: dict[str, str] = {}
        target_names = {"name", "description", "category"}

        for item in node.body:
            # 타입 어노테이션 할당: name: str = "value"
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                if item.target.id in target_names and item.value:
                    val = self._get_const_value(item.value)
                    if val is not None:
                        attrs[item.target.id] = str(val)

            # 일반 할당: name = "value"
            elif isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name) and target.id in target_names:
                        val = self._get_const_value(item.value)
                        if val is not None:
                            attrs[target.id] = str(val)

        return attrs

    def _extract_tools(self, node: ast.ClassDef) -> list[ToolInfo]:
        """_register_tools() 메서드에서 도구 등록 호출을 추출한다.

        `self.register_tool(ToolDefinition(name="...", description="..."))` 패턴.
        """
        tools: list[ToolInfo] = []
        register_method = self._find_method(node, "_register_tools")
        if register_method is None:
            return tools

        for stmt in ast.walk(register_method):
            if not isinstance(stmt, ast.Call):
                continue
            # self.register_tool(...) 호출 찾기
            if not self._is_method_call(stmt, "register_tool"):
                continue
            # 첫 번째 인자가 ToolDefinition(...) 호출인지
            if not stmt.args:
                continue
            tool_call = stmt.args[0]
            if not isinstance(tool_call, ast.Call):
                continue
            tool_info = self._parse_tool_definition(tool_call)
            if tool_info:
                tools.append(tool_info)

        return tools

    def _extract_actions(self, node: ast.ClassDef) -> list[ActionInfo]:
        """execute() 메서드에서 액션 디스패치를 추출한다.

        `if action == "action_name":` 패턴을 찾는다.
        """
        actions: list[ActionInfo] = []
        execute_method = self._find_method(node, "execute")
        if execute_method is None:
            return actions

        for stmt in ast.walk(execute_method):
            if not isinstance(stmt, ast.Compare):
                continue
            # action == "..." 패턴
            if not (
                isinstance(stmt.left, ast.Name)
                and stmt.left.id == "action"
                and len(stmt.ops) == 1
                and isinstance(stmt.ops[0], ast.Eq)
                and len(stmt.comparators) == 1
            ):
                continue
            val = self._get_const_value(stmt.comparators[0])
            if val is not None:
                # 핸들러 메서드 이름 추정: await self.method(...)
                handler = self._find_handler_for_action(execute_method, str(val))
                actions.append(ActionInfo(
                    action_name=str(val),
                    handler_method=handler,
                ))

        return actions

    def _extract_methods(self, node: ast.ClassDef) -> list[MethodInfo]:
        """클래스의 메서드 시그니처를 추출한다."""
        methods: list[MethodInfo] = []
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                params = self._extract_parameters(item)
                ret = ""
                if item.returns:
                    ret = ast.unparse(item.returns)
                docstring = ast.get_docstring(item) or ""
                methods.append(MethodInfo(
                    name=item.name,
                    is_async=isinstance(item, ast.AsyncFunctionDef),
                    parameters=params,
                    return_annotation=ret,
                    docstring=docstring,
                ))
        return methods

    # ──────────────────────────────────────────
    # AST Helper Methods
    # ──────────────────────────────────────────

    def _find_method(
        self, node: ast.ClassDef, name: str,
    ) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        """클래스에서 특정 이름의 메서드를 찾는다."""
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if item.name == name:
                    return item
        return None

    def _is_method_call(self, call: ast.Call, method_name: str) -> bool:
        """self.method_name(...) 호출인지 확인한다."""
        if isinstance(call.func, ast.Attribute):
            if (
                call.func.attr == method_name
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "self"
            ):
                return True
        return False

    def _parse_tool_definition(self, call: ast.Call) -> ToolInfo | None:
        """ToolDefinition(...) 호출에서 ToolInfo를 파싱한다."""
        name = ""
        description = ""
        parameters: dict = {}

        for kw in call.keywords:
            if kw.arg == "name":
                val = self._get_const_value(kw.value)
                if val is not None:
                    name = str(val)
            elif kw.arg == "description":
                val = self._get_const_value(kw.value)
                if val is not None:
                    description = str(val)
            elif kw.arg == "parameters":
                # parameters는 복잡한 dict이므로 ast.literal_eval 시도
                try:
                    parameters = ast.literal_eval(kw.value)
                except (ValueError, TypeError):
                    pass

        if not name:
            return None
        return ToolInfo(name=name, description=description, parameters=parameters)

    def _find_handler_for_action(
        self,
        execute_node: ast.FunctionDef | ast.AsyncFunctionDef,
        action_name: str,
    ) -> str:
        """액션에 해당하는 핸들러 메서드 이름을 찾는다.

        `if action == "name": return await self.handler(...)` 패턴.
        """
        for stmt in ast.walk(execute_node):
            if not isinstance(stmt, ast.If):
                continue
            # if action == "action_name" 인지 확인
            test = stmt.test
            if not isinstance(test, ast.Compare):
                continue
            if not (
                isinstance(test.left, ast.Name)
                and test.left.id == "action"
                and len(test.comparators) == 1
            ):
                continue
            val = self._get_const_value(test.comparators[0])
            if str(val) != action_name:
                continue
            # body에서 return await self.method(...) 찾기
            for body_stmt in stmt.body:
                if isinstance(body_stmt, ast.Return) and body_stmt.value:
                    return self._extract_call_name(body_stmt.value)
        return ""

    def _extract_call_name(self, node: ast.expr) -> str:
        """self.method(...) 또는 await self.method(...)에서 method 이름 추출."""
        # await self.method(...)
        if isinstance(node, ast.Await) and isinstance(node.value, ast.Call):
            return self._extract_call_name(node.value)
        # self.method(...)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "self":
                return node.func.attr
        return ""

    def _extract_parameters(
        self, func: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> list[ParameterInfo]:
        """함수 파라미터를 추출한다 (self 제외)."""
        params: list[ParameterInfo] = []
        args = func.args

        # defaults 오프셋 (뒤에서부터 매핑)
        num_defaults = len(args.defaults)
        num_args = len(args.args)

        for i, arg in enumerate(args.args):
            if arg.arg == "self":
                continue
            annotation = ""
            if arg.annotation:
                annotation = ast.unparse(arg.annotation)
            has_default = i >= (num_args - num_defaults)
            params.append(ParameterInfo(
                name=arg.arg,
                annotation=annotation,
                has_default=has_default,
            ))

        return params

    def _get_name(self, node: ast.expr) -> str:
        """AST 노드에서 이름을 추출한다."""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        return ""

    def _get_const_value(self, node: ast.expr) -> Any:
        """AST 상수 노드에서 값을 추출한다."""
        if isinstance(node, ast.Constant):
            return node.value
        return None

    def _file_to_module(self, file_path: Path) -> str:
        """파일 경로를 모듈 점 표기로 변환한다.

        `src/matsci_builder/agents/simulation/mlip_runner.py`
        → `matsci_builder.agents.simulation.mlip_runner`
        """
        parts = file_path.resolve().parts
        # "matsci_builder" 시작점 찾기
        try:
            idx = list(parts).index("matsci_builder")
        except ValueError:
            # 경로에 matsci_builder가 없으면 파일명 기반으로
            return file_path.stem

        module_parts = list(parts[idx:])
        # .py 확장자 제거
        if module_parts[-1].endswith(".py"):
            module_parts[-1] = module_parts[-1][:-3]
        return ".".join(module_parts)
