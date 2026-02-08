"""DataScout Agent — 재료 데이터베이스 검색.

Materials Project와 AFLOW 데이터베이스에서 구조와 물성을 검색한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 지원하는 데이터베이스
SUPPORTED_DATABASES: list[str] = ["materials_project", "aflow"]


class DataScoutAgent(BaseAgent):
    """재료 데이터베이스에서 구조와 물성을 검색하는 Agent.

    Materials Project API와 AFLOW REST API를 통해
    재료 정보를 검색한다.
    """

    name: str = "data_scout"
    description: str = "재료 데이터베이스에서 구조와 물성을 검색한다"
    category: str = "data"

    def _register_tools(self) -> None:
        """데이터 검색 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="search_materials",
            description="재료 데이터베이스에서 재료를 검색한다",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "database": {"type": "string"},
                    "max_results": {"type": "integer"},
                },
                "required": ["query"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="get_structure",
            description="재료 ID로 구조 정보를 조회한다",
            parameters={
                "type": "object",
                "properties": {
                    "material_id": {"type": "string"},
                    "database": {"type": "string"},
                },
                "required": ["material_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "search_materials" | "get_structure"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "search_materials":
            return await self.search_materials(
                query=payload.get("query", ""),
                database=payload.get("database", "materials_project"),
                max_results=payload.get("max_results", 10),
            )
        if action == "get_structure":
            return await self.get_structure(
                material_id=payload.get("material_id", ""),
                database=payload.get("database", "materials_project"),
            )
        return {"error": f"Unknown action: {action}"}

    async def search_materials(
        self,
        query: str,
        database: str = "materials_project",
        max_results: int = 10,
    ) -> dict[str, Any]:
        """재료를 검색한다.

        Args:
            query: 검색어 (화학식 또는 키워드)
            database: 데이터베이스 ("materials_project" | "aflow")
            max_results: 최대 결과 수

        Returns:
            {"materials": [...], "total": int, "database": str}
        """
        materials: list[dict[str, Any]] = []

        if database == "materials_project":
            materials = await self._search_mp(query, max_results)
        elif database == "aflow":
            materials = await self._search_aflow(query, max_results)

        self._logger.info(
            "materials_searched",
            query=query[:50],
            database=database,
            total=len(materials),
        )

        return {
            "materials": materials[:max_results],
            "total": len(materials),
            "database": database,
        }

    async def _search_mp(
        self, query: str, max_results: int
    ) -> list[dict[str, Any]]:
        """Materials Project API로 재료를 검색한다.

        Args:
            query: 화학식 또는 검색어
            max_results: 최대 결과 수

        Returns:
            재료 정보 리스트
        """
        try:
            from mp_api.client import MPRester

            with MPRester() as mpr:
                docs = mpr.materials.summary.search(
                    formula=query,
                    num_chunks=1,
                    chunk_size=max_results,
                )

            materials: list[dict[str, Any]] = []
            for doc in docs[:max_results]:
                materials.append({
                    "material_id": str(doc.material_id),
                    "formula": str(doc.formula_pretty),
                    "energy_above_hull": doc.energy_above_hull,
                    "band_gap": doc.band_gap,
                    "database": "materials_project",
                })
            return materials

        except ImportError:
            self._logger.warning("mp_api_not_installed")
            return []
        except Exception as e:
            self._logger.error("mp_search_error", error=str(e))
            return []

    async def _search_aflow(
        self, query: str, max_results: int
    ) -> list[dict[str, Any]]:
        """AFLOW REST API로 재료를 검색한다.

        Args:
            query: 화학식
            max_results: 최대 결과 수

        Returns:
            재료 정보 리스트
        """
        try:
            import aiohttp

            url = f"http://aflowlib.duke.edu/API/aflux/?species({query}),paging(1,{max_results})"

            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        self._logger.warning(
                            "aflow_error", status=resp.status
                        )
                        return []
                    data = await resp.json()

            materials: list[dict[str, Any]] = []
            entries = data if isinstance(data, list) else [data]
            for entry in entries[:max_results]:
                materials.append({
                    "material_id": entry.get("auid", ""),
                    "formula": entry.get("compound", ""),
                    "energy_above_hull": entry.get("enthalpy_formation_atom"),
                    "band_gap": entry.get("Egap"),
                    "database": "aflow",
                })
            return materials

        except ImportError:
            self._logger.warning("aiohttp_not_installed")
            return []
        except Exception as e:
            self._logger.error("aflow_search_error", error=str(e))
            return []

    async def get_structure(
        self, material_id: str, database: str = "materials_project"
    ) -> dict[str, Any]:
        """재료 구조 정보를 조회한다.

        Args:
            material_id: 재료 ID (예: "mp-149")
            database: 데이터베이스

        Returns:
            구조 정보 dict
        """
        self._logger.info(
            "get_structure",
            material_id=material_id,
            database=database,
        )

        return {
            "material_id": material_id,
            "formula": "",
            "structure_dict": {},
            "properties": {},
            "database": database,
        }
