"""config/schema.py 테스트."""

import pytest
from pydantic import ValidationError

from matsci_builder.config.schema import (
    AgentsConfig,
    LLMConfig,
    LLMProvider,
    MatSciConfig,
    MemoryConfig,
    MLConfig,
    PDCAConfig,
    SimulationConfig,
    MLIPModelConfig,
)


class TestMatSciConfig:
    """MatSciConfig 최상위 모델 테스트."""

    def test_minimal_config(self):
        """project_name만 있으면 생성 가능하고 나머지는 기본값."""
        config = MatSciConfig(project_name="test-project")
        assert config.project_name == "test-project"
        assert config.version == "0.3.0"
        assert config.llm.provider == LLMProvider.ANTHROPIC
        assert config.llm.model == "claude-sonnet-4-20250514"
        assert "pm" in config.agents.core

    def test_full_config(self):
        """모든 필드가 채워진 Config 생성."""
        config = MatSciConfig(
            project_name="full-project",
            version="1.0.0",
            llm=LLMConfig(
                provider=LLMProvider.OPENAI,
                model="gpt-4o",
                api_key_env="OPENAI_API_KEY",
            ),
            simulation=SimulationConfig(
                mlip={"mace": MLIPModelConfig(available=True, version="0.3.6")},
            ),
            ml=MLConfig(cuda="12.4", gpus=2),
            pdca=PDCAConfig(auto_mode=True, max_iterations=5),
            agents=AgentsConfig(
                data=["literature"],
                simulation=["mlip_runner"],
            ),
        )
        assert config.llm.provider == LLMProvider.OPENAI
        assert config.simulation.mlip["mace"].available is True
        assert config.ml.gpus == 2
        assert config.pdca.auto_mode is True

    def test_invalid_temperature(self):
        """temperature > 2.0이면 ValidationError."""
        with pytest.raises(ValidationError):
            LLMConfig(temperature=3.0)

    def test_invalid_temperature_negative(self):
        """temperature < 0이면 ValidationError."""
        with pytest.raises(ValidationError):
            LLMConfig(temperature=-0.1)

    def test_invalid_max_iterations_zero(self):
        """max_iterations = 0이면 ValidationError."""
        with pytest.raises(ValidationError):
            PDCAConfig(max_iterations=0)

    def test_invalid_max_iterations_over(self):
        """max_iterations > 100이면 ValidationError."""
        with pytest.raises(ValidationError):
            PDCAConfig(max_iterations=101)

    def test_llm_fallback_chain(self):
        """fallback 재귀 Config 생성."""
        config = LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            fallback=LLMConfig(
                provider=LLMProvider.OPENAI,
                model="gpt-4o",
                api_key_env="OPENAI_API_KEY",
            ),
        )
        assert config.fallback is not None
        assert config.fallback.provider == LLMProvider.OPENAI

    def test_agents_config_defaults(self):
        """core Agent는 기본 포함."""
        agents = AgentsConfig()
        assert "pm" in agents.core
        assert "planner" in agents.core
        assert "router" in agents.core
        assert "builder" in agents.core
        assert "report_writer" in agents.output

    def test_model_dump_json(self):
        """model_dump(mode='json')이 직렬화 가능."""
        config = MatSciConfig(project_name="test")
        data = config.model_dump(mode="json")
        assert isinstance(data, dict)
        assert data["project_name"] == "test"
        assert data["llm"]["provider"] == "anthropic"

    def test_working_max_size_invalid(self):
        """working_max_size <= 0이면 ValidationError."""
        with pytest.raises(ValidationError):
            MemoryConfig(working_max_size=0)
