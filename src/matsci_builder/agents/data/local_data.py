"""LocalData Agent — 로컬 파일 파싱.

CIF, POSCAR, CSV, JSON 등 로컬 데이터 파일을 파싱하여
구조 및 데이터를 추출한다.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 지원하는 파일 확장자
SUPPORTED_EXTENSIONS: list[str] = [".cif", ".vasp", ".poscar", ".csv", ".json"]

# 구조 파일 확장자
_STRUCTURE_EXTENSIONS: set[str] = {".cif", ".vasp", ".poscar"}


class LocalDataAgent(BaseAgent):
    """로컬 파일을 파싱하여 구조 및 데이터를 추출하는 Agent.

    CIF/POSCAR은 pymatgen으로, CSV/JSON은 표준 라이브러리로 처리한다.
    """

    name: str = "local_data"
    description: str = "로컬 파일을 파싱하여 구조 및 데이터를 추출한다"
    category: str = "data"

    def _register_tools(self) -> None:
        """파일 파싱 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="parse_file",
            description="로컬 파일을 파싱한다",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                },
                "required": ["path"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="list_files",
            description="디렉토리의 파일 목록을 조회한다",
            parameters={
                "type": "object",
                "properties": {
                    "directory": {"type": "string"},
                    "extensions": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["directory"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="parse_directory",
            description="디렉토리 내 파일을 일괄 파싱한다",
            parameters={
                "type": "object",
                "properties": {
                    "directory": {"type": "string"},
                    "extensions": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["directory"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "parse_file" | "list_files" | "parse_directory"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "parse_file":
            return await self.parse_file(path=payload.get("path", ""))
        if action == "list_files":
            return await self.list_files(
                directory=payload.get("directory", ""),
                extensions=payload.get("extensions"),
            )
        if action == "parse_directory":
            return await self.parse_directory(
                directory=payload.get("directory", ""),
                extensions=payload.get("extensions"),
            )
        return {"error": f"Unknown action: {action}"}

    async def parse_file(self, path: str) -> dict[str, Any]:
        """파일을 파싱한다.

        Args:
            path: 파일 경로

        Returns:
            {"path": str, "format": str, "data": Any, "metadata": dict}
        """
        file_path = Path(path)
        suffix = file_path.suffix.lower()

        self._logger.info("parse_file", path=str(file_path), format=suffix)

        if suffix in _STRUCTURE_EXTENSIONS:
            data = await self._parse_structure(str(file_path))
            fmt = "structure"
        elif suffix == ".csv":
            data = await self._parse_csv(str(file_path))
            fmt = "csv"
        elif suffix == ".json":
            data = await self._parse_json(str(file_path))
            fmt = "json"
        else:
            return {
                "path": str(file_path),
                "format": "unknown",
                "data": None,
                "metadata": {"error": f"Unsupported extension: {suffix}"},
            }

        return {
            "path": str(file_path),
            "format": fmt,
            "data": data,
            "metadata": {"size_bytes": file_path.stat().st_size if file_path.exists() else 0},
        }

    async def _parse_structure(self, path: str) -> dict[str, Any]:
        """pymatgen으로 구조 파일을 파싱한다.

        Args:
            path: 파일 경로

        Returns:
            구조 정보 dict
        """
        try:
            from pymatgen.core import Structure

            structure = Structure.from_file(path)
            return {
                "formula": str(structure.composition.reduced_formula),
                "num_sites": len(structure),
                "lattice": {
                    "a": structure.lattice.a,
                    "b": structure.lattice.b,
                    "c": structure.lattice.c,
                },
                "species": [str(s) for s in structure.species],
            }

        except ImportError:
            self._logger.warning("pymatgen_not_installed")
            return {"error": "pymatgen not installed"}
        except Exception as e:
            self._logger.error("structure_parse_error", error=str(e))
            return {"error": str(e)}

    async def _parse_csv(self, path: str) -> dict[str, Any]:
        """CSV 파일을 파싱한다.

        Args:
            path: 파일 경로

        Returns:
            {"columns": [...], "rows": int, "sample": [...]}
        """
        rows: list[dict[str, str]] = []
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames or []
            for row in reader:
                rows.append(dict(row))

        return {
            "columns": list(columns),
            "rows": len(rows),
            "sample": rows[:5],
        }

    async def _parse_json(self, path: str) -> Any:
        """JSON 파일을 파싱한다.

        Args:
            path: 파일 경로

        Returns:
            파싱된 JSON 데이터
        """
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    async def list_files(
        self,
        directory: str,
        extensions: list[str] | None = None,
    ) -> dict[str, Any]:
        """디렉토리의 파일 목록을 조회한다.

        Args:
            directory: 디렉토리 경로
            extensions: 필터할 확장자 (기본: SUPPORTED_EXTENSIONS)

        Returns:
            {"directory": str, "files": [...], "total": int}
        """
        dir_path = Path(directory)
        if extensions is None:
            extensions = SUPPORTED_EXTENSIONS

        ext_set = {e.lower() for e in extensions}
        files: list[str] = []

        if dir_path.is_dir():
            for p in sorted(dir_path.iterdir()):
                if p.is_file() and p.suffix.lower() in ext_set:
                    files.append(str(p))

        self._logger.info(
            "list_files",
            directory=directory,
            total=len(files),
        )

        return {
            "directory": directory,
            "files": files,
            "total": len(files),
        }

    async def parse_directory(
        self,
        directory: str,
        extensions: list[str] | None = None,
    ) -> dict[str, Any]:
        """디렉토리 내 파일을 일괄 파싱한다.

        Args:
            directory: 디렉토리 경로
            extensions: 필터할 확장자

        Returns:
            {"directory": str, "results": [...], "total": int, "errors": int}
        """
        listing = await self.list_files(directory, extensions)
        results: list[dict[str, Any]] = []
        errors = 0

        for file_path in listing["files"]:
            result = await self.parse_file(file_path)
            if result.get("format") == "unknown":
                errors += 1
            results.append(result)

        self._logger.info(
            "parse_directory",
            directory=directory,
            total=len(results),
            errors=errors,
        )

        return {
            "directory": directory,
            "results": results,
            "total": len(results),
            "errors": errors,
        }
