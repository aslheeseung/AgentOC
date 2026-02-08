"""DFTRunner Agent — DFT 계산 실행.

VASP, Quantum ESPRESSO 등 DFT 코드를 실행하고 결과를 수집한다.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 지원하는 DFT 코드
SUPPORTED_CODES: list[str] = ["vasp", "quantum_espresso"]


class DFTRunnerAgent(BaseAgent):
    """DFT 계산을 실행하고 결과를 수집하는 Agent.

    VASP/QE 등의 DFT 코드 입력 파일을 생성하고
    계산을 제출/모니터링한다.
    """

    name: str = "dft_runner"
    description: str = "DFT 계산을 실행하고 결과를 수집한다"
    category: str = "simulation"

    def _register_tools(self) -> None:
        """DFT 계산 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="run_calculation",
            description="DFT 계산을 실행한다",
            parameters={
                "type": "object",
                "properties": {
                    "structure_dict": {"type": "object"},
                    "code": {"type": "string"},
                    "params": {"type": "object"},
                },
                "required": ["structure_dict"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="check_status",
            description="계산 작업 상태를 확인한다",
            parameters={
                "type": "object",
                "properties": {
                    "job_id": {"type": "string"},
                },
                "required": ["job_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "run_calculation" | "check_status"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "run_calculation":
            return await self.run_calculation(
                structure_dict=payload.get("structure_dict", {}),
                code=payload.get("code", "vasp"),
                params=payload.get("params"),
            )
        if action == "check_status":
            return await self.check_status(
                job_id=payload.get("job_id", ""),
            )
        return {"error": f"Unknown action: {action}"}

    async def run_calculation(
        self,
        structure_dict: dict[str, Any],
        code: str = "vasp",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """DFT 계산을 실행한다.

        Args:
            structure_dict: pymatgen Structure dict
            code: DFT 코드 ("vasp" | "quantum_espresso")
            params: 계산 파라미터 (INCAR 설정 등)

        Returns:
            작업 정보 dict
        """
        if params is None:
            params = {}

        job_id = str(uuid.uuid4())

        self._logger.info(
            "run_calculation_start",
            code=code,
            job_id=job_id,
        )

        return {
            "job_id": job_id,
            "code": code,
            "params": params,
            "status": "submitted",
        }

    async def check_status(self, job_id: str) -> dict[str, Any]:
        """계산 작업 상태를 확인한다.

        Args:
            job_id: 작업 ID

        Returns:
            상태 정보 dict
        """
        self._logger.info("check_status", job_id=job_id)

        return {
            "job_id": job_id,
            "status": "running",
            "progress": 0.0,
        }
