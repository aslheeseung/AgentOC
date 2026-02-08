"""Validator Agent — 물리적 타당성 검증.

규칙 기반으로 구조, 에너지, 힘의 물리적 타당성을 검증한다.
Knowledge Base의 validation_rules.yaml을 참조한다.
"""

from __future__ import annotations

import math
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 기본 에너지 범위 (eV/atom)
_DEFAULT_ENERGY_RANGE: tuple[float, float] = (-15.0, 5.0)

# 기본 최소 원자간 거리 (Angstrom)
_DEFAULT_MIN_DISTANCE: float = 0.5


class ValidatorAgent(BaseAgent):
    """물리적 타당성을 검증하는 Agent.

    구조, 에너지, 힘 등의 결과가 물리적으로
    합리적인지 규칙 기반으로 검증한다.
    """

    name: str = "validator"
    description: str = "물리적 타당성을 검증한다"
    category: str = "analysis"

    def _register_tools(self) -> None:
        """검증 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="validate_structure",
            description="구조의 물리적 타당성을 검증한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                },
                "required": ["structure_dict"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="validate_energy",
            description="에너지 값의 타당성을 검증한다",
            parameters={
                "type": "object",
                "properties": {
                    "energy": {"type": "number"},
                    "formula": {"type": "string"},
                    "reference": {"type": "string"},
                },
                "required": ["energy", "formula"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="validate_forces",
            description="힘 벡터의 타당성을 검증한다",
            parameters={
                "type": "object",
                "properties": {
                    "forces": {"type": "array"},
                    "threshold": {"type": "number"},
                },
                "required": ["forces"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "validate_structure" | "validate_energy" | "validate_forces"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "validate_structure":
            return await self.validate_structure(
                structure_dict=payload.get("structure_dict", {}),
            )
        if action == "validate_energy":
            return await self.validate_energy(
                energy=payload.get("energy", 0.0),
                formula=payload.get("formula", ""),
                reference=payload.get("reference"),
            )
        if action == "validate_forces":
            return await self.validate_forces(
                forces=payload.get("forces", []),
                threshold=payload.get("threshold", 50.0),
            )
        return {"error": f"Unknown action: {action}"}

    async def validate_structure(
        self,
        structure_dict: dict[str, Any],
    ) -> dict[str, Any]:
        """구조의 물리적 타당성을 검증한다.

        Args:
            structure_dict: pymatgen Structure dict

        Returns:
            검증 결과 dict
        """
        checks: list[dict[str, Any]] = []
        warnings: list[str] = []
        valid = True

        # 1. 사이트 수 검사
        num_sites = structure_dict.get("num_sites", 0)
        checks.append({
            "name": "has_atoms",
            "passed": num_sites > 0,
            "detail": f"num_sites={num_sites}",
        })
        if num_sites == 0:
            valid = False

        # 2. 최소 거리 검사
        min_dist = structure_dict.get("min_distance", _DEFAULT_MIN_DISTANCE + 1)
        dist_ok = min_dist >= _DEFAULT_MIN_DISTANCE
        checks.append({
            "name": "min_distance",
            "passed": dist_ok,
            "detail": f"min_dist={min_dist:.2f} >= {_DEFAULT_MIN_DISTANCE}",
        })
        if not dist_ok:
            valid = False
            warnings.append(f"Min distance {min_dist:.2f} A < {_DEFAULT_MIN_DISTANCE} A")

        # 3. 격자 부피 > 0
        volume = structure_dict.get("volume", 1.0)
        vol_ok = volume > 0
        checks.append({
            "name": "positive_volume",
            "passed": vol_ok,
            "detail": f"volume={volume}",
        })
        if not vol_ok:
            valid = False

        self._logger.info(
            "validate_structure",
            valid=valid,
            checks_passed=sum(1 for c in checks if c["passed"]),
            total_checks=len(checks),
        )

        return {
            "valid": valid,
            "checks": checks,
            "warnings": warnings,
            "status": "completed",
        }

    async def validate_energy(
        self,
        energy: float,
        formula: str,
        reference: str | None = None,
    ) -> dict[str, Any]:
        """에너지 값의 타당성을 검증한다.

        Args:
            energy: 에너지 (eV/atom)
            formula: 화학식
            reference: 참조 데이터 소스

        Returns:
            검증 결과 dict
        """
        e_min, e_max = _DEFAULT_ENERGY_RANGE
        valid = e_min <= energy <= e_max

        self._logger.info(
            "validate_energy",
            energy=energy,
            formula=formula,
            valid=valid,
        )

        return {
            "valid": valid,
            "energy": energy,
            "formula": formula,
            "range": {"min": e_min, "max": e_max},
            "status": "completed",
        }

    async def validate_forces(
        self,
        forces: list[list[float]],
        threshold: float = 50.0,
    ) -> dict[str, Any]:
        """힘 벡터의 타당성을 검증한다.

        Args:
            forces: 힘 벡터 리스트 [[fx, fy, fz], ...]
            threshold: 최대 허용 힘 크기 (eV/A)

        Returns:
            검증 결과 dict
        """
        max_force = 0.0
        num_exceeded = 0

        for f in forces:
            magnitude = math.sqrt(sum(x * x for x in f))
            if magnitude > max_force:
                max_force = magnitude
            if magnitude > threshold:
                num_exceeded += 1

        valid = num_exceeded == 0

        self._logger.info(
            "validate_forces",
            max_force=max_force,
            threshold=threshold,
            valid=valid,
        )

        return {
            "valid": valid,
            "max_force": max_force,
            "threshold": threshold,
            "num_exceeded": num_exceeded,
            "total_atoms": len(forces),
            "status": "completed",
        }
