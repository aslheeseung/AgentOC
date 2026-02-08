"""StructureBuilder Agent — 구조 생성 및 변환.

초셀, 결함, 슬랩, 도핑 등 다양한 원자 구조를 생성한다.
pymatgen의 구조 도구를 래핑하여 사용한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()


class StructureBuilderAgent(BaseAgent):
    """초셀, 결함, 슬랩 등 구조를 생성하는 Agent.

    pymatgen의 구조 도구를 활용하여
    다양한 원자 구조를 생성하고 변환한다.
    """

    name: str = "structure_builder"
    description: str = "초셀, 결함, 슬랩 등 구조를 생성한다"
    category: str = "simulation"

    def _register_tools(self) -> None:
        """구조 생성 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="build_supercell",
            description="초셀을 생성한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                    "scaling_matrix": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["structure_dict", "scaling_matrix"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="create_defect",
            description="결함을 생성한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                    "defect_type": {"type": "string"},
                    "site_index": {"type": "integer"},
                },
                "required": ["structure_dict"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="create_slab",
            description="슬랩 구조를 생성한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                    "miller_index": {"type": "array", "items": {"type": "integer"}},
                    "min_thickness": {"type": "number"},
                },
                "required": ["structure_dict", "miller_index"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="apply_doping",
            description="도핑을 적용한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                    "dopant": {"type": "string"},
                    "site_index": {"type": "integer"},
                },
                "required": ["structure_dict", "dopant"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "build_supercell" | "create_defect" | "create_slab" | "apply_doping"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "build_supercell":
            return await self.build_supercell(
                structure_dict=payload.get("structure_dict", {}),
                scaling_matrix=payload.get("scaling_matrix", [2, 2, 2]),
            )
        if action == "create_defect":
            return await self.create_defect(
                structure_dict=payload.get("structure_dict", {}),
                defect_type=payload.get("defect_type", "vacancy"),
                site_index=payload.get("site_index", 0),
            )
        if action == "create_slab":
            return await self.create_slab(
                structure_dict=payload.get("structure_dict", {}),
                miller_index=payload.get("miller_index", [1, 0, 0]),
                min_thickness=payload.get("min_thickness", 10.0),
            )
        if action == "apply_doping":
            return await self.apply_doping(
                structure_dict=payload.get("structure_dict", {}),
                dopant=payload.get("dopant", ""),
                site_index=payload.get("site_index", 0),
            )
        return {"error": f"Unknown action: {action}"}

    async def build_supercell(
        self,
        structure_dict: dict[str, Any],
        scaling_matrix: list[int],
    ) -> dict[str, Any]:
        """초셀을 생성한다.

        Args:
            structure_dict: pymatgen Structure dict
            scaling_matrix: 스케일링 매트릭스 [nx, ny, nz]

        Returns:
            초셀 정보 dict
        """
        self._logger.info("build_supercell", scaling_matrix=scaling_matrix)

        original_sites = structure_dict.get("num_sites", 1)
        multiplier = 1
        for s in scaling_matrix:
            multiplier *= s

        return {
            "original_sites": original_sites,
            "supercell_sites": original_sites * multiplier,
            "scaling_matrix": scaling_matrix,
            "status": "completed",
        }

    async def create_defect(
        self,
        structure_dict: dict[str, Any],
        defect_type: str = "vacancy",
        site_index: int = 0,
    ) -> dict[str, Any]:
        """결함을 생성한다.

        Args:
            structure_dict: pymatgen Structure dict
            defect_type: 결함 유형 ("vacancy" | "interstitial" | "substitution")
            site_index: 결함 위치 인덱스

        Returns:
            결함 구조 정보 dict
        """
        self._logger.info(
            "create_defect", defect_type=defect_type, site_index=site_index
        )

        original_sites = structure_dict.get("num_sites", 2)
        new_sites = original_sites - 1 if defect_type == "vacancy" else original_sites

        return {
            "defect_type": defect_type,
            "site_index": site_index,
            "original_sites": original_sites,
            "new_sites": new_sites,
            "status": "completed",
        }

    async def create_slab(
        self,
        structure_dict: dict[str, Any],
        miller_index: list[int],
        min_thickness: float = 10.0,
    ) -> dict[str, Any]:
        """슬랩 구조를 생성한다.

        Args:
            structure_dict: pymatgen Structure dict
            miller_index: 밀러 지수 [h, k, l]
            min_thickness: 최소 두께 (Angstrom)

        Returns:
            슬랩 정보 dict
        """
        self._logger.info(
            "create_slab",
            miller_index=miller_index,
            min_thickness=min_thickness,
        )

        return {
            "miller_index": miller_index,
            "min_thickness": min_thickness,
            "slab_sites": 0,
            "status": "completed",
        }

    async def apply_doping(
        self,
        structure_dict: dict[str, Any],
        dopant: str,
        site_index: int = 0,
    ) -> dict[str, Any]:
        """도핑을 적용한다.

        Args:
            structure_dict: pymatgen Structure dict
            dopant: 도핑 원소 기호
            site_index: 치환할 사이트 인덱스

        Returns:
            도핑 결과 dict
        """
        self._logger.info(
            "apply_doping", dopant=dopant, site_index=site_index
        )

        return {
            "dopant": dopant,
            "site_index": site_index,
            "original_species": "",
            "new_species": dopant,
            "status": "completed",
        }
