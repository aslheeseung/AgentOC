"""cli/init_wizard.py 테스트."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from matsci_builder.cli.init_wizard import InitWizard
from matsci_builder.config.detector import ToolDetectionResult
from matsci_builder.config.schema import LLMConfig, LLMProvider, MatSciConfig


def _make_results() -> dict[str, ToolDetectionResult]:
    """테스트용 감지 결과."""
    return {
        "mace": ToolDetectionResult(name="mace", available=True, version="0.3.6"),
        "chgnet": ToolDetectionResult(name="chgnet", available=False),
        "pytorch": ToolDetectionResult(name="pytorch", available=True, version="2.4.0"),
        "ase": ToolDetectionResult(name="ase", available=True, version="3.23.0"),
        "mp_api": ToolDetectionResult(name="mp_api", available=False),
        "vasp": ToolDetectionResult(name="vasp", available=False),
        "optuna": ToolDetectionResult(name="optuna", available=False),
    }


class TestInitWizard:
    """InitWizard 테스트."""

    def test_wizard_init(self):
        """InitWizard 생성."""
        wizard = InitWizard()
        assert wizard._detector is not None

    async def test_detect_environment(self):
        """환경 감지 호출."""
        wizard = InitWizard()
        wizard._detector = MagicMock()
        wizard._detector.detect_all = AsyncMock(return_value=_make_results())

        results = await wizard.detect_environment()
        assert "mace" in results
        wizard._detector.detect_all.assert_called_once()

    def test_display_results(self, capsys):
        """Rich Table 출력 (에러 없이 실행)."""
        wizard = InitWizard()
        # display_results는 console.print를 사용하므로 에러 없이 호출되면 OK
        wizard.display_results(_make_results())

    def test_generate_config(self):
        """Config 생성."""
        wizard = InitWizard()
        results = _make_results()
        llm = LLMConfig(provider=LLMProvider.ANTHROPIC)

        config = wizard.generate_config("test-project", llm, results)

        assert isinstance(config, MatSciConfig)
        assert config.project_name == "test-project"
        assert config.llm.provider == LLMProvider.ANTHROPIC

    def test_generate_config_with_agents(self):
        """Agent 추천 반영."""
        wizard = InitWizard()
        results = _make_results()
        llm = LLMConfig()

        config = wizard.generate_config("test", llm, results)

        # mace available → mlip_runner in simulation
        assert "mlip_runner" in config.agents.simulation
        # pytorch available → ml agents
        assert "training" in config.agents.ml

    def test_save_config(self, tmp_path):
        """YAML 저장."""
        wizard = InitWizard()
        config = MatSciConfig(project_name="save-test")
        path = str(tmp_path / "test.yaml")

        wizard.save_config(config, path)

        from pathlib import Path
        assert Path(path).exists()
