"""MatSci Agent Builder 설정 스키마.

Pydantic v2 기반으로 matsci-builder.yaml의 전체 구조를 정의한다.
모든 설정은 이 스키마를 통해 검증된다.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ──────────────────────────────────────────────
# Enum
# ──────────────────────────────────────────────


class LLMProvider(str, Enum):
    """지원하는 LLM 제공자."""

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OLLAMA = "ollama"


# ──────────────────────────────────────────────
# 보조 Config 모델
# ──────────────────────────────────────────────


class ToolConfig(BaseModel):
    """공통 도구 설정. extra 필드를 허용하여 도구별 추가 옵션을 저장할 수 있다."""

    model_config = ConfigDict(extra="allow")

    available: bool = False
    version: Optional[str] = None


class WandBConfig(BaseModel):
    """Weights & Biases 설정."""

    available: bool = False
    project: Optional[str] = None
    entity: Optional[str] = None


class DataSourceConfig(BaseModel):
    """외부 데이터 소스 설정."""

    enabled: bool = False
    api_key_env: Optional[str] = None


# ──────────────────────────────────────────────
# LLM Config
# ──────────────────────────────────────────────


class LLMConfig(BaseModel):
    """LLM 제공자 설정. fallback 체인을 지원한다."""

    provider: LLMProvider = LLMProvider.ANTHROPIC
    model: str = "claude-sonnet-4-20250514"
    api_key_env: str = "ANTHROPIC_API_KEY"
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, gt=0)
    fallback: Optional[LLMConfig] = None


# ──────────────────────────────────────────────
# Data Config
# ──────────────────────────────────────────────


class DataConfig(BaseModel):
    """데이터 소스 설정."""

    materials_project: DataSourceConfig = Field(
        default_factory=lambda: DataSourceConfig(api_key_env="MP_API_KEY")
    )
    aflow: DataSourceConfig = Field(default_factory=DataSourceConfig)
    local_paths: list[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Simulation Config
# ──────────────────────────────────────────────


class MLIPModelConfig(BaseModel):
    """개별 MLIP 모델 설정."""

    available: bool = False
    version: Optional[str] = None
    models: list[str] = Field(default_factory=list)
    gpu: bool = False


class DFTConfig(BaseModel):
    """DFT 코드 설정."""

    available: bool = False
    path: Optional[str] = None
    version: Optional[str] = None
    pseudopotential_path: Optional[str] = None


class SimulationConfig(BaseModel):
    """시뮬레이션 도구 설정."""

    mlip: dict[str, MLIPModelConfig] = Field(default_factory=dict)
    dft: dict[str, DFTConfig] = Field(default_factory=dict)
    md: dict[str, ToolConfig] = Field(default_factory=dict)


# ──────────────────────────────────────────────
# ML Config
# ──────────────────────────────────────────────


class MLConfig(BaseModel):
    """머신러닝 프레임워크 설정."""

    pytorch: Optional[ToolConfig] = None
    pyg: Optional[ToolConfig] = None
    cuda: Optional[str] = None
    gpus: int = Field(default=0, ge=0)
    optuna: Optional[ToolConfig] = None
    wandb: Optional[WandBConfig] = None
    matbench: Optional[ToolConfig] = None


# ──────────────────────────────────────────────
# Memory Config
# ──────────────────────────────────────────────


class VectorStoreConfig(BaseModel):
    """벡터 스토어 설정."""

    provider: str = "chromadb"
    persist_dir: str = ".matsci-builder/vectordb"
    embedding_model: Optional[str] = None
    collection_prefix: str = "matsci"


class ResearchCardConfig(BaseModel):
    """Research Card 저장 설정."""

    db_path: str = ".matsci-builder/sessions/session.db"


class MemoryConfig(BaseModel):
    """메모리 시스템 설정."""

    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    research_cards: ResearchCardConfig = Field(default_factory=ResearchCardConfig)
    lessons_learned_path: str = ".matsci-builder/lessons.yaml"
    session_history_path: str = ".matsci-builder/sessions/"
    working_max_size: int = Field(default=1000, gt=0)


# ──────────────────────────────────────────────
# PDCA Config
# ──────────────────────────────────────────────


class PDCAConfig(BaseModel):
    """PDCA 사이클 설정."""

    auto_mode: bool = False
    max_iterations: int = Field(default=10, ge=1, le=100)
    human_checkpoints: list[str] = Field(
        default_factory=lambda: ["plan.hypothesize", "act.decision"]
    )


# ──────────────────────────────────────────────
# Agents Config
# ──────────────────────────────────────────────


class AgentsConfig(BaseModel):
    """활성화할 Agent 목록. 여기 있는 Agent만 빌드된다."""

    core: list[str] = Field(
        default_factory=lambda: ["pm", "planner", "router", "builder"]
    )
    data: list[str] = Field(default_factory=list)
    simulation: list[str] = Field(default_factory=list)
    ml: list[str] = Field(default_factory=list)
    analysis: list[str] = Field(default_factory=list)
    experiment: list[str] = Field(default_factory=list)
    output: list[str] = Field(default_factory=lambda: ["report_writer"])


# ──────────────────────────────────────────────
# 최상위 Config
# ──────────────────────────────────────────────


class MatSciConfig(BaseModel):
    """matsci-builder.yaml의 루트 설정 모델."""

    model_config = ConfigDict(
        validate_default=True,
        str_strip_whitespace=True,
    )

    project_name: str
    version: str = "0.3.0"
    llm: LLMConfig = Field(default_factory=LLMConfig)
    data: DataConfig = Field(default_factory=DataConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    ml: MLConfig = Field(default_factory=MLConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    pdca: PDCAConfig = Field(default_factory=PDCAConfig)
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
