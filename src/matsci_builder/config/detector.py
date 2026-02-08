"""환경 자동 감지.

시스템에 설치된 재료과학 도구(MLIP, DFT, ML 프레임워크 등)를 자동으로 감지하고,
감지 결과에 따라 활성화할 Agent 목록과 설정을 구성한다.
"""

from __future__ import annotations

import asyncio
import platform
import sys
from dataclasses import dataclass, field

import structlog

from .schema import (
    AgentsConfig,
    DFTConfig,
    MLConfig,
    MLIPModelConfig,
    SimulationConfig,
    ToolConfig,
    WandBConfig,
)

logger = structlog.get_logger()

_IS_WINDOWS = platform.system() == "Windows"
_PYTHON = sys.executable


# ──────────────────────────────────────────────
# 감지 결과 데이터 클래스
# ──────────────────────────────────────────────


@dataclass
class ToolDetectionResult:
    """단일 도구 감지 결과."""

    name: str
    available: bool
    version: str | None = None
    details: dict = field(default_factory=dict)
    error: str | None = None


_NOT_FOUND = ToolDetectionResult(name="", available=False)


# ──────────────────────────────────────────────
# EnvironmentDetector
# ──────────────────────────────────────────────


class EnvironmentDetector:
    """시스템에 설치된 도구를 자동 감지한다."""

    CHECKS: dict[str, str] = {
        # MLIP
        "mace": f'{_PYTHON} -c "import mace; print(mace.__version__)"',
        "chgnet": f'{_PYTHON} -c "import chgnet; print(chgnet.__version__)"',
        "severnet": f'{_PYTHON} -c "import sevenet; print(sevenet.__version__)"',
        "m3gnet": f'{_PYTHON} -c "import m3gnet; print(m3gnet.__version__)"',
        "mattersim": f'{_PYTHON} -c "import mattersim; print(mattersim.__version__)"',
        "orb": f'{_PYTHON} -c "import orb_models; print(orb_models.__version__)"',
        # Simulation
        "ase": f'{_PYTHON} -c "import ase; print(ase.__version__)"',
        "lammps": f'{_PYTHON} -c "import lammps; print(lammps.__version__)"',
        "pymatgen": f'{_PYTHON} -c "import pymatgen; print(pymatgen.__version__)"',
        # DFT
        "vasp": "where vasp_std" if _IS_WINDOWS else "which vasp_std",
        "qe": "where pw.x" if _IS_WINDOWS else "which pw.x",
        # ML
        "pytorch": f'{_PYTHON} -c "import torch; print(torch.__version__)"',
        "pyg": f'{_PYTHON} -c "import torch_geometric; print(torch_geometric.__version__)"',
        "cuda": (
            f'{_PYTHON} -c "'
            "import torch; "
            "print(torch.version.cuda if torch.cuda.is_available() else '')"
            '"'
        ),
        "gpu_count": f'{_PYTHON} -c "import torch; print(torch.cuda.device_count())"',
        "optuna": f'{_PYTHON} -c "import optuna; print(optuna.__version__)"',
        "wandb": f'{_PYTHON} -c "import wandb; print(wandb.__version__)"',
        "matbench": (
            f'{_PYTHON} -c "'
            "from matbench.bench import MatbenchBenchmark; print('available')"
            '"'
        ),
        # Data
        "mp_api": (
            f'{_PYTHON} -c "'
            "from mp_api.client import MPRester; print('available')"
            '"'
        ),
    }

    async def detect_one(
        self, name: str, command: str, timeout: float = 10.0
    ) -> ToolDetectionResult:
        """단일 도구 감지를 실행한다.

        Args:
            name: 도구 이름
            command: 감지 명령어
            timeout: 타임아웃 (초)

        Returns:
            ToolDetectionResult
        """
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=timeout
            )

            if proc.returncode == 0:
                version = stdout.decode().strip() or None
                logger.debug("도구 감지 성공", tool=name, version=version)
                return ToolDetectionResult(
                    name=name, available=True, version=version
                )
            else:
                return ToolDetectionResult(
                    name=name,
                    available=False,
                    error=stderr.decode().strip()[:200],
                )
        except asyncio.TimeoutError:
            logger.warning("도구 감지 타임아웃", tool=name)
            return ToolDetectionResult(
                name=name, available=False, error="timeout"
            )
        except Exception as e:
            logger.warning("도구 감지 에러", tool=name, error=str(e))
            return ToolDetectionResult(
                name=name, available=False, error=str(e)[:200]
            )

    async def detect_all(self) -> dict[str, ToolDetectionResult]:
        """모든 도구를 병렬로 감지한다.

        Returns:
            도구 이름 → 감지 결과 dict
        """
        logger.info("환경 감지 시작", tool_count=len(self.CHECKS))
        tasks = [self.detect_one(name, cmd) for name, cmd in self.CHECKS.items()]
        results_list = await asyncio.gather(*tasks)
        results = {r.name: r for r in results_list}

        available_count = sum(1 for r in results.values() if r.available)
        logger.info(
            "환경 감지 완료",
            total=len(results),
            available=available_count,
        )
        return results

    def suggest_agents(
        self, results: dict[str, ToolDetectionResult]
    ) -> AgentsConfig:
        """감지 결과에 따라 활성화할 Agent 목록을 결정한다.

        Args:
            results: detect_all()의 결과

        Returns:
            AgentsConfig
        """
        agents = AgentsConfig()

        # Data Agents
        agents.data.append("literature")
        agents.data.append("local_data")
        if self._is_available(results, "mp_api"):
            agents.data.append("data_scout")

        # Simulation Agents
        mlip_names = ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"]
        mlip_available = any(self._is_available(results, m) for m in mlip_names)
        if mlip_available:
            agents.simulation.append("mlip_runner")

        has_structure_tool = self._is_available(results, "ase") or self._is_available(
            results, "pymatgen"
        )
        if has_structure_tool:
            agents.simulation.append("structure_builder")

        has_dft = self._is_available(results, "vasp") or self._is_available(
            results, "qe"
        )
        if has_dft:
            agents.simulation.append("dft_runner")

        # ML Agents
        if self._is_available(results, "pytorch"):
            agents.ml.extend(["dataset_builder", "training", "evaluation"])
            if self._is_available(results, "optuna"):
                agents.ml.append("hpo")
            if has_dft:
                agents.ml.append("active_learning")

        # Analysis Agents
        agents.analysis.append("validator")
        if self._is_available(results, "ase"):
            agents.analysis.append("property_analyzer")

        return agents

    def build_simulation_config(
        self, results: dict[str, ToolDetectionResult]
    ) -> SimulationConfig:
        """감지 결과에서 SimulationConfig를 구성한다.

        Args:
            results: detect_all()의 결과

        Returns:
            SimulationConfig
        """
        has_gpu = self._is_available(results, "cuda")

        mlip: dict[str, MLIPModelConfig] = {}
        for name in ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"]:
            r = results.get(name)
            if r and r.available:
                mlip[name] = MLIPModelConfig(
                    available=True,
                    version=r.version,
                    gpu=has_gpu,
                )

        dft: dict[str, DFTConfig] = {}
        for name in ["vasp", "qe"]:
            r = results.get(name)
            if r and r.available:
                dft[name] = DFTConfig(available=True, path=r.version)

        md: dict[str, ToolConfig] = {}
        for name in ["ase", "lammps"]:
            r = results.get(name)
            if r and r.available:
                md[name] = ToolConfig(available=True, version=r.version)

        return SimulationConfig(mlip=mlip, dft=dft, md=md)

    def build_ml_config(
        self, results: dict[str, ToolDetectionResult]
    ) -> MLConfig:
        """감지 결과에서 MLConfig를 구성한다.

        Args:
            results: detect_all()의 결과

        Returns:
            MLConfig
        """
        cuda_version: str | None = None
        gpus = 0

        cuda_result = results.get("cuda")
        if cuda_result and cuda_result.available and cuda_result.version:
            cuda_version = cuda_result.version

        gpu_result = results.get("gpu_count")
        if gpu_result and gpu_result.available and gpu_result.version:
            try:
                gpus = int(gpu_result.version)
            except ValueError:
                gpus = 0

        wandb_config: WandBConfig | None = None
        if self._is_available(results, "wandb"):
            wandb_config = WandBConfig(available=True)

        return MLConfig(
            pytorch=self._to_tool_config(results, "pytorch"),
            pyg=self._to_tool_config(results, "pyg"),
            cuda=cuda_version,
            gpus=gpus,
            optuna=self._to_tool_config(results, "optuna"),
            wandb=wandb_config,
            matbench=self._to_tool_config(results, "matbench"),
        )

    # ──────────────────────────────────────────
    # 내부 헬퍼
    # ──────────────────────────────────────────

    @staticmethod
    def _is_available(
        results: dict[str, ToolDetectionResult], name: str
    ) -> bool:
        """도구가 사용 가능한지 확인한다."""
        r = results.get(name)
        return r is not None and r.available

    @staticmethod
    def _to_tool_config(
        results: dict[str, ToolDetectionResult], name: str
    ) -> ToolConfig | None:
        """감지 결과를 ToolConfig로 변환한다."""
        r = results.get(name)
        if r and r.available:
            return ToolConfig(available=True, version=r.version)
        return None
