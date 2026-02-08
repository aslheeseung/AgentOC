"""config/detector.py 테스트."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from matsci_builder.config.detector import EnvironmentDetector, ToolDetectionResult
from matsci_builder.config.schema import AgentsConfig


@pytest.fixture
def detector() -> EnvironmentDetector:
    return EnvironmentDetector()


def _make_result(name: str, available: bool, version: str | None = None) -> ToolDetectionResult:
    """테스트용 ToolDetectionResult 생성 헬퍼."""
    return ToolDetectionResult(name=name, available=available, version=version)


def _make_results(**kwargs: tuple[bool, str | None]) -> dict[str, ToolDetectionResult]:
    """여러 도구의 감지 결과를 한 번에 생성. kwargs: name=(available, version)."""
    return {name: _make_result(name, avail, ver) for name, (avail, ver) in kwargs.items()}


class TestDetectOne:
    """detect_one 메서드 테스트."""

    async def test_detect_one_success(self, detector):
        """설치된 도구 감지 — Python 자체를 감지한다."""
        result = await detector.detect_one(
            "python",
            f'python -c "print(42)"',
            timeout=5.0,
        )
        assert result.available is True
        assert result.version == "42"

    async def test_detect_one_failure(self, detector):
        """미설치 도구 감지 — 존재하지 않는 모듈."""
        result = await detector.detect_one(
            "nonexistent",
            'python -c "import nonexistent_module_xyz"',
            timeout=5.0,
        )
        assert result.available is False
        assert result.error is not None

    async def test_detect_one_timeout(self, detector):
        """타임아웃 처리."""
        result = await detector.detect_one(
            "slow_tool",
            'python -c "import time; time.sleep(10)"',
            timeout=0.5,
        )
        assert result.available is False
        assert result.error == "timeout"


class TestDetectAll:
    """detect_all 메서드 테스트."""

    async def test_detect_all_returns_all_tools(self, detector):
        """전체 감지가 모든 도구에 대한 결과를 반환한다."""
        # 실제 환경에서 실행 (일부는 설치 안 되어있을 수 있음)
        results = await detector.detect_all()
        assert len(results) == len(detector.CHECKS)
        for name in detector.CHECKS:
            assert name in results
            assert isinstance(results[name], ToolDetectionResult)


class TestSuggestAgents:
    """suggest_agents 메서드 테스트."""

    def test_suggest_agents_minimal(self, detector):
        """아무 도구도 없으면 core + output + 기본 data/analysis만."""
        results = _make_results()
        agents = detector.suggest_agents(results)

        # core는 기본값
        assert "pm" in agents.core
        assert "report_writer" in agents.output
        # 기본 활성화되는 agent
        assert "literature" in agents.data
        assert "local_data" in agents.data
        assert "validator" in agents.analysis
        # 선택적 agent는 비활성
        assert "mlip_runner" not in agents.simulation
        assert "dataset_builder" not in agents.ml

    def test_suggest_agents_ml_only(self, detector):
        """PyTorch만 있으면 ML Agent 3개 활성화."""
        results = _make_results(
            pytorch=(True, "2.4.0"),
        )
        agents = detector.suggest_agents(results)
        assert "dataset_builder" in agents.ml
        assert "training" in agents.ml
        assert "evaluation" in agents.ml
        assert "hpo" not in agents.ml  # optuna 없음

    def test_suggest_agents_ml_with_optuna(self, detector):
        """PyTorch + Optuna → HPO 추가."""
        results = _make_results(
            pytorch=(True, "2.4.0"),
            optuna=(True, "3.6.0"),
        )
        agents = detector.suggest_agents(results)
        assert "hpo" in agents.ml

    def test_suggest_agents_ml_with_dft(self, detector):
        """PyTorch + DFT → active_learning 추가."""
        results = _make_results(
            pytorch=(True, "2.4.0"),
            vasp=(True, "/usr/bin/vasp_std"),
        )
        agents = detector.suggest_agents(results)
        assert "active_learning" in agents.ml
        assert "dft_runner" in agents.simulation

    def test_suggest_agents_full(self, detector):
        """전부 설치되면 모든 Agent 활성화."""
        results = _make_results(
            mace=(True, "0.3.6"),
            chgnet=(True, "0.3.8"),
            ase=(True, "3.23"),
            pymatgen=(True, "2024.1"),
            pytorch=(True, "2.4.0"),
            pyg=(True, "2.5.0"),
            optuna=(True, "3.6"),
            vasp=(True, "/usr/bin/vasp_std"),
            mp_api=(True, "available"),
            cuda=(True, "12.4"),
        )
        agents = detector.suggest_agents(results)
        assert "mlip_runner" in agents.simulation
        assert "structure_builder" in agents.simulation
        assert "dft_runner" in agents.simulation
        assert "data_scout" in agents.data
        assert "hpo" in agents.ml
        assert "active_learning" in agents.ml
        assert "property_analyzer" in agents.analysis


class TestBuildConfigs:
    """build_simulation_config, build_ml_config 테스트."""

    def test_build_simulation_config(self, detector):
        """MLIP 감지 → SimulationConfig 생성."""
        results = _make_results(
            mace=(True, "0.3.6"),
            chgnet=(True, "0.3.8"),
            ase=(True, "3.23"),
            cuda=(True, "12.4"),
        )
        sim = detector.build_simulation_config(results)
        assert "mace" in sim.mlip
        assert sim.mlip["mace"].available is True
        assert sim.mlip["mace"].version == "0.3.6"
        assert sim.mlip["mace"].gpu is True
        assert "ase" in sim.md

    def test_build_simulation_config_empty(self, detector):
        """아무것도 감지 안되면 빈 config."""
        results = _make_results()
        sim = detector.build_simulation_config(results)
        assert len(sim.mlip) == 0
        assert len(sim.dft) == 0
        assert len(sim.md) == 0

    def test_build_ml_config_with_gpu(self, detector):
        """CUDA 감지 → GPU 정보 포함."""
        results = _make_results(
            pytorch=(True, "2.4.0"),
            pyg=(True, "2.5.0"),
            cuda=(True, "12.4"),
            gpu_count=(True, "2"),
            optuna=(True, "3.6"),
        )
        ml = detector.build_ml_config(results)
        assert ml.pytorch is not None
        assert ml.pytorch.version == "2.4.0"
        assert ml.cuda == "12.4"
        assert ml.gpus == 2
        assert ml.optuna is not None

    def test_build_ml_config_no_gpu(self, detector):
        """GPU 없으면 cuda=None, gpus=0."""
        results = _make_results(
            pytorch=(True, "2.4.0"),
        )
        ml = detector.build_ml_config(results)
        assert ml.cuda is None
        assert ml.gpus == 0
