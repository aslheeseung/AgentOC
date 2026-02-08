# [Design] config-system

- **Feature**: F01 config-system
- **Date**: 2026-02-08
- **Author**: MatSci Team
- **Plan Reference**: [config-system.plan.md](../../01-plan/features/config-system.plan.md)

---

## 1. 설계 개요

Config 시스템은 3개 모듈로 구성된다:

```
config/
├── schema.py      # 데이터 모델 정의 (Pydantic v2)
├── loader.py      # YAML ↔ Config 변환
└── detector.py    # 환경 자동 감지
```

**의존 관계:**

```
schema.py ◄── loader.py
    ▲              ▲
    │              │
detector.py ───────┘
```

---

## 2. schema.py — Pydantic v2 스키마

### 2.1 클래스 계층

```
MatSciConfig (최상위)
├── LLMConfig
│   └── LLMConfig (fallback, 재귀)
├── DataConfig
│   └── DataSourceConfig
├── SimulationConfig
│   ├── MLIPModelConfig
│   ├── DFTConfig
│   └── ToolConfig
├── MLConfig
│   ├── ToolConfig
│   └── WandBConfig
├── MemoryConfig
│   ├── VectorStoreConfig
│   └── ResearchCardConfig
├── PDCAConfig
└── AgentsConfig
```

### 2.2 전체 모델 정의

```python
"""config/schema.py — MatSci Agent Builder 설정 스키마"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# ──────────────────────────────────────────────
# Enum 정의
# ──────────────────────────────────────────────

class LLMProvider(str, Enum):
    """지원하는 LLM 제공자"""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OLLAMA = "ollama"


# ──────────────────────────────────────────────
# 보조 Config 모델
# ──────────────────────────────────────────────

class ToolConfig(BaseModel):
    """공통 도구 설정"""
    model_config = ConfigDict(extra="allow")

    available: bool = False
    version: Optional[str] = None


class WandBConfig(BaseModel):
    """Weights & Biases 설정"""
    available: bool = False
    project: Optional[str] = None
    entity: Optional[str] = None


class DataSourceConfig(BaseModel):
    """데이터 소스 설정"""
    enabled: bool = False
    api_key_env: Optional[str] = None  # 환경변수 이름


# ──────────────────────────────────────────────
# LLM Config
# ──────────────────────────────────────────────

class LLMConfig(BaseModel):
    """LLM 제공자 설정"""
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
    """데이터 소스 설정"""
    materials_project: DataSourceConfig = Field(
        default_factory=lambda: DataSourceConfig(api_key_env="MP_API_KEY")
    )
    aflow: DataSourceConfig = Field(default_factory=DataSourceConfig)
    local_paths: list[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Simulation Config
# ──────────────────────────────────────────────

class MLIPModelConfig(BaseModel):
    """개별 MLIP 모델 설정"""
    available: bool = False
    version: Optional[str] = None
    models: list[str] = Field(default_factory=list)  # 사용 가능한 체크포인트
    gpu: bool = False


class DFTConfig(BaseModel):
    """DFT 코드 설정"""
    available: bool = False
    path: Optional[str] = None  # 실행 파일 경로
    version: Optional[str] = None
    pseudopotential_path: Optional[str] = None


class SimulationConfig(BaseModel):
    """시뮬레이션 도구 설정"""
    mlip: dict[str, MLIPModelConfig] = Field(default_factory=dict)
    dft: dict[str, DFTConfig] = Field(default_factory=dict)
    md: dict[str, ToolConfig] = Field(default_factory=dict)


# ──────────────────────────────────────────────
# ML Config
# ──────────────────────────────────────────────

class MLConfig(BaseModel):
    """머신러닝 프레임워크 설정"""
    pytorch: Optional[ToolConfig] = None
    pyg: Optional[ToolConfig] = None
    cuda: Optional[str] = None          # CUDA 버전 (예: "12.4")
    gpus: int = Field(default=0, ge=0)
    optuna: Optional[ToolConfig] = None
    wandb: Optional[WandBConfig] = None
    matbench: Optional[ToolConfig] = None


# ──────────────────────────────────────────────
# Memory Config
# ──────────────────────────────────────────────

class VectorStoreConfig(BaseModel):
    """벡터 스토어 설정"""
    provider: str = "chromadb"
    persist_dir: str = ".matsci-builder/vectordb"
    embedding_model: Optional[str] = None  # None이면 LLM provider 기본값 사용
    collection_prefix: str = "matsci"


class ResearchCardConfig(BaseModel):
    """Research Card 저장 설정"""
    db_path: str = ".matsci-builder/sessions/session.db"


class MemoryConfig(BaseModel):
    """메모리 시스템 설정"""
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    research_cards: ResearchCardConfig = Field(default_factory=ResearchCardConfig)
    lessons_learned_path: str = ".matsci-builder/lessons.yaml"
    session_history_path: str = ".matsci-builder/sessions/"
    working_max_size: int = Field(default=1000, gt=0)


# ──────────────────────────────────────────────
# PDCA Config
# ──────────────────────────────────────────────

class PDCAConfig(BaseModel):
    """PDCA 사이클 설정"""
    auto_mode: bool = False
    max_iterations: int = Field(default=10, ge=1, le=100)
    human_checkpoints: list[str] = Field(
        default_factory=lambda: ["plan.hypothesize", "act.decision"]
    )


# ──────────────────────────────────────────────
# Agents Config
# ──────────────────────────────────────────────

class AgentsConfig(BaseModel):
    """활성화할 Agent 목록. 여기 있는 Agent만 빌드됨."""
    core: list[str] = Field(
        default_factory=lambda: ["pm", "planner", "router", "builder"]
    )
    data: list[str] = Field(default_factory=list)
    simulation: list[str] = Field(default_factory=list)
    ml: list[str] = Field(default_factory=list)
    analysis: list[str] = Field(default_factory=list)
    experiment: list[str] = Field(default_factory=list)
    output: list[str] = Field(
        default_factory=lambda: ["report_writer"]
    )


# ──────────────────────────────────────────────
# 최상위 Config
# ──────────────────────────────────────────────

class MatSciConfig(BaseModel):
    """matsci-builder.yaml의 루트 설정 모델"""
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
```

### 2.3 모델 관계 및 검증 규칙

| 모델 | 검증 규칙 |
|------|-----------|
| `LLMConfig` | `temperature`: 0.0~2.0, `max_tokens` > 0 |
| `MLConfig.gpus` | >= 0 |
| `PDCAConfig.max_iterations` | 1~100 |
| `MemoryConfig.working_max_size` | > 0 |
| `MatSciConfig.project_name` | 필수 (빈 문자열 불가) |

---

## 3. loader.py — Config 로드/저장

### 3.1 클래스 설계

```python
"""config/loader.py — YAML 설정 파일 로드/저장/검증"""

import os
from pathlib import Path

import structlog
import yaml
from pydantic import ValidationError

from .schema import MatSciConfig

logger = structlog.get_logger()

DEFAULT_CONFIG_PATH = "matsci-builder.yaml"


class ConfigError(Exception):
    """Config 관련 에러 기본 클래스"""


class ConfigNotFoundError(ConfigError):
    """설정 파일을 찾을 수 없음"""


class ConfigValidationError(ConfigError):
    """설정 검증 실패"""


class ConfigLoader:
    """YAML 설정 파일 로드/저장/검증"""

    @staticmethod
    def load(path: str | Path = DEFAULT_CONFIG_PATH) -> MatSciConfig:
        """YAML 파일에서 Config를 로드하고 검증한다.

        Args:
            path: YAML 파일 경로

        Returns:
            검증된 MatSciConfig 인스턴스

        Raises:
            ConfigNotFoundError: 파일이 존재하지 않을 때
            ConfigValidationError: Pydantic 검증 실패 시
        """

    @staticmethod
    def save(config: MatSciConfig, path: str | Path = DEFAULT_CONFIG_PATH) -> None:
        """Config를 YAML 파일로 저장한다.

        Args:
            config: 저장할 MatSciConfig 인스턴스
            path: 저장할 YAML 파일 경로
        """

    @staticmethod
    def validate(data: dict) -> MatSciConfig:
        """dict 데이터를 MatSciConfig로 검증한다.

        Args:
            data: YAML에서 파싱된 dict

        Returns:
            검증된 MatSciConfig 인스턴스

        Raises:
            ConfigValidationError: 검증 실패 시
        """

    @staticmethod
    def check_api_keys(config: MatSciConfig) -> dict[str, bool]:
        """Config에 명시된 API 키 환경변수 존재 여부를 확인한다.

        Returns:
            {"ANTHROPIC_API_KEY": True, "MP_API_KEY": False, ...}
        """

    @staticmethod
    def merge(base: MatSciConfig, updates: dict) -> MatSciConfig:
        """기존 Config에 업데이트를 머지한다.

        Args:
            base: 기존 Config
            updates: 머지할 dict (부분 업데이트 가능)

        Returns:
            머지된 새 MatSciConfig
        """
```

### 3.2 메서드 상세 동작

#### `load()` 흐름

```
path (str)
  │
  ├── Path 존재 확인 → 없으면 ConfigNotFoundError
  │
  ├── yaml.safe_load(file) → dict
  │
  ├── MatSciConfig(**data) → Pydantic 검증
  │   └── 실패 → ConfigValidationError (원본 ValidationError 포함)
  │
  ├── check_api_keys(config) → 경고 로그 (키 없으면)
  │
  └── 반환: MatSciConfig
```

#### `save()` 흐름

```
config (MatSciConfig)
  │
  ├── config.model_dump(mode="json", exclude_none=True) → dict
  │
  ├── 부모 디렉토리 생성 (Path.parent.mkdir)
  │
  ├── yaml.dump(data, file, default_flow_style=False,
  │             allow_unicode=True, sort_keys=False)
  │
  └── 로그: "Config saved to {path}"
```

#### `merge()` 흐름

```
base (MatSciConfig) + updates (dict)
  │
  ├── base_dict = base.model_dump()
  │
  ├── deep_merge(base_dict, updates) → merged_dict
  │   └── 재귀적으로 dict 합침, list는 교체
  │
  ├── MatSciConfig(**merged_dict) → 검증
  │
  └── 반환: 새 MatSciConfig
```

### 3.3 YAML 출력 예시

```yaml
# matsci-builder.yaml
project_name: my-research
version: "0.3.0"

llm:
  provider: anthropic
  model: claude-sonnet-4-20250514
  api_key_env: ANTHROPIC_API_KEY
  temperature: 0.0
  max_tokens: 4096

data:
  materials_project:
    enabled: true
    api_key_env: MP_API_KEY
  local_paths:
    - ./data/structures/

simulation:
  mlip:
    mace:
      available: true
      version: "0.3.6"
      models: ["small", "medium", "large"]
      gpu: true
    chgnet:
      available: true
      version: "0.3.8"
      models: []
      gpu: false
  md:
    ase:
      available: true
      version: "3.23.0"

ml:
  pytorch:
    available: true
    version: "2.4.0"
  pyg:
    available: true
    version: "2.5.0"
  cuda: "12.4"
  gpus: 1

memory:
  vector_store:
    provider: chromadb
    persist_dir: .matsci-builder/vectordb
  research_cards:
    db_path: .matsci-builder/sessions/session.db

pdca:
  auto_mode: false
  max_iterations: 10
  human_checkpoints:
    - plan.hypothesize
    - act.decision

agents:
  core: [pm, planner, router, builder]
  data: [literature, data_scout]
  simulation: [mlip_runner, structure_builder]
  ml: [dataset_builder, training, evaluation]
  analysis: [property_analyzer, validator]
  output: [report_writer]
```

---

## 4. detector.py — 환경 자동 감지

### 4.1 클래스 설계

```python
"""config/detector.py — 환경 자동 감지"""

import asyncio
import platform
import subprocess
from dataclasses import dataclass, field

import structlog

from .schema import (
    AgentsConfig,
    DFTConfig,
    MLConfig,
    MLIPModelConfig,
    SimulationConfig,
    ToolConfig,
)

logger = structlog.get_logger()


@dataclass
class ToolDetectionResult:
    """단일 도구 감지 결과"""
    name: str
    available: bool
    version: str | None = None
    details: dict = field(default_factory=dict)
    error: str | None = None


class EnvironmentDetector:
    """시스템에 설치된 도구를 자동 감지한다."""

    # 감지 명령어 매핑
    CHECKS: dict[str, str] = {
        # MLIP
        "mace": "python -c \"import mace; print(mace.__version__)\"",
        "chgnet": "python -c \"import chgnet; print(chgnet.__version__)\"",
        "severnet": "python -c \"import sevenet; print(sevenet.__version__)\"",
        "m3gnet": "python -c \"import m3gnet; print(m3gnet.__version__)\"",
        "mattersim": "python -c \"import mattersim; print(mattersim.__version__)\"",
        "orb": "python -c \"import orb_models; print(orb_models.__version__)\"",
        # Simulation
        "ase": "python -c \"import ase; print(ase.__version__)\"",
        "lammps": "python -c \"import lammps; print(lammps.__version__)\"",
        "pymatgen": "python -c \"import pymatgen; print(pymatgen.__version__)\"",
        # DFT
        "vasp": "which vasp_std" if platform.system() != "Windows"
                else "where vasp_std",
        "qe": "which pw.x" if platform.system() != "Windows"
              else "where pw.x",
        # ML
        "pytorch": "python -c \"import torch; print(torch.__version__)\"",
        "pyg": "python -c \"import torch_geometric; print(torch_geometric.__version__)\"",
        "cuda": "python -c \"import torch; print(torch.version.cuda if torch.cuda.is_available() else '')\"",
        "gpu_count": "python -c \"import torch; print(torch.cuda.device_count())\"",
        "optuna": "python -c \"import optuna; print(optuna.__version__)\"",
        "wandb": "python -c \"import wandb; print(wandb.__version__)\"",
        "matbench": "python -c \"from matbench.bench import MatbenchBenchmark; print('available')\"",
        # Data
        "mp_api": "python -c \"from mp_api.client import MPRester; print('available')\"",
    }

    async def detect_one(self, name: str, command: str,
                         timeout: float = 10.0) -> ToolDetectionResult:
        """단일 도구 감지를 실행한다.

        Args:
            name: 도구 이름
            command: 감지 명령어
            timeout: 타임아웃 (초)

        Returns:
            ToolDetectionResult
        """

    async def detect_all(self) -> dict[str, ToolDetectionResult]:
        """모든 도구를 병렬로 감지한다.

        Returns:
            도구 이름 → 감지 결과 dict
        """

    def suggest_agents(self, results: dict[str, ToolDetectionResult]) -> AgentsConfig:
        """감지 결과에 따라 활성화할 Agent 목록을 결정한다.

        Args:
            results: detect_all()의 결과

        Returns:
            AgentsConfig
        """

    def build_simulation_config(
        self, results: dict[str, ToolDetectionResult]
    ) -> SimulationConfig:
        """감지 결과에서 SimulationConfig를 구성한다."""

    def build_ml_config(
        self, results: dict[str, ToolDetectionResult]
    ) -> MLConfig:
        """감지 결과에서 MLConfig를 구성한다."""
```

### 4.2 `detect_one()` 상세 동작

```python
async def detect_one(self, name: str, command: str,
                     timeout: float = 10.0) -> ToolDetectionResult:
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
            return ToolDetectionResult(
                name=name, available=True, version=version
            )
        else:
            return ToolDetectionResult(
                name=name, available=False,
                error=stderr.decode().strip()
            )
    except asyncio.TimeoutError:
        return ToolDetectionResult(
            name=name, available=False, error="timeout"
        )
    except Exception as e:
        return ToolDetectionResult(
            name=name, available=False, error=str(e)
        )
```

### 4.3 `detect_all()` 상세 동작

```python
async def detect_all(self) -> dict[str, ToolDetectionResult]:
    tasks = [
        self.detect_one(name, cmd)
        for name, cmd in self.CHECKS.items()
    ]
    results_list = await asyncio.gather(*tasks)
    return {r.name: r for r in results_list}
```

### 4.4 `suggest_agents()` 로직

```python
def suggest_agents(self, results: dict[str, ToolDetectionResult]) -> AgentsConfig:
    agents = AgentsConfig()  # core + output은 기본값으로 이미 포함

    # Data Agents
    if results.get("mp_api", _FALSE).available:
        agents.data.append("data_scout")
    agents.data.append("literature")  # 외부 API만 사용, 항상 가능
    agents.data.append("local_data")  # 로컬 파일 파싱, 항상 가능

    # Simulation Agents
    mlip_available = any(
        results.get(m, _FALSE).available
        for m in ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"]
    )
    if mlip_available:
        agents.simulation.append("mlip_runner")

    if results.get("ase", _FALSE).available or results.get("pymatgen", _FALSE).available:
        agents.simulation.append("structure_builder")

    has_dft = any(
        results.get(d, _FALSE).available for d in ["vasp", "qe"]
    )
    if has_dft:
        agents.simulation.append("dft_runner")

    # ML Agents
    if results.get("pytorch", _FALSE).available:
        agents.ml.extend(["dataset_builder", "training", "evaluation"])

        if results.get("optuna", _FALSE).available:
            agents.ml.append("hpo")

        if has_dft:
            agents.ml.append("active_learning")

    # Analysis Agents
    agents.analysis.append("validator")  # 규칙 기반, 항상 가능
    if results.get("ase", _FALSE).available:
        agents.analysis.append("property_analyzer")

    return agents
```

### 4.5 `build_simulation_config()` 로직

```python
def build_simulation_config(
    self, results: dict[str, ToolDetectionResult]
) -> SimulationConfig:
    mlip = {}
    for name in ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"]:
        r = results.get(name)
        if r and r.available:
            mlip[name] = MLIPModelConfig(
                available=True,
                version=r.version,
                gpu=results.get("cuda", _FALSE).available,
            )

    dft = {}
    for name in ["vasp", "qe"]:
        r = results.get(name)
        if r and r.available:
            dft[name] = DFTConfig(available=True, path=r.version)

    md = {}
    for name in ["ase", "lammps"]:
        r = results.get(name)
        if r and r.available:
            md[name] = ToolConfig(available=True, version=r.version)

    return SimulationConfig(mlip=mlip, dft=dft, md=md)
```

### 4.6 `build_ml_config()` 로직

```python
def build_ml_config(
    self, results: dict[str, ToolDetectionResult]
) -> MLConfig:
    def _tool(name: str) -> ToolConfig | None:
        r = results.get(name)
        return ToolConfig(available=True, version=r.version) if r and r.available else None

    cuda_version = None
    gpus = 0
    if results.get("cuda", _FALSE).available and results["cuda"].version:
        cuda_version = results["cuda"].version
    if results.get("gpu_count", _FALSE).available:
        try:
            gpus = int(results["gpu_count"].version or "0")
        except ValueError:
            gpus = 0

    return MLConfig(
        pytorch=_tool("pytorch"),
        pyg=_tool("pyg"),
        cuda=cuda_version,
        gpus=gpus,
        optuna=_tool("optuna"),
        wandb=WandBConfig(available=results.get("wandb", _FALSE).available)
            if results.get("wandb", _FALSE).available else None,
        matbench=_tool("matbench"),
    )
```

---

## 5. `__init__.py` — Public API

```python
"""config/ 패키지 공개 API"""

from .detector import EnvironmentDetector, ToolDetectionResult
from .loader import ConfigError, ConfigLoader, ConfigNotFoundError, ConfigValidationError
from .schema import (
    AgentsConfig,
    DataConfig,
    DFTConfig,
    LLMConfig,
    LLMProvider,
    MatSciConfig,
    MemoryConfig,
    MLConfig,
    MLIPModelConfig,
    PDCAConfig,
    SimulationConfig,
    ToolConfig,
    VectorStoreConfig,
)

__all__ = [
    # Schema
    "MatSciConfig",
    "LLMConfig",
    "LLMProvider",
    "DataConfig",
    "SimulationConfig",
    "MLIPModelConfig",
    "DFTConfig",
    "ToolConfig",
    "MLConfig",
    "MemoryConfig",
    "VectorStoreConfig",
    "PDCAConfig",
    "AgentsConfig",
    # Loader
    "ConfigLoader",
    "ConfigError",
    "ConfigNotFoundError",
    "ConfigValidationError",
    # Detector
    "EnvironmentDetector",
    "ToolDetectionResult",
]
```

---

## 6. 테스트 설계

### 6.1 test_schema.py

| 테스트 | 설명 |
|--------|------|
| `test_minimal_config` | `project_name`만 있으면 생성 가능, 나머지 기본값 |
| `test_full_config` | 모든 필드가 채워진 Config 생성 |
| `test_invalid_temperature` | `temperature` > 2.0이면 ValidationError |
| `test_invalid_max_iterations` | `max_iterations` = 0이면 ValidationError |
| `test_llm_fallback_chain` | `fallback` 재귀 Config 생성 |
| `test_agents_config_defaults` | core Agent는 기본 포함 |
| `test_model_dump_json` | `model_dump(mode="json")`이 직렬화 가능 |
| `test_extra_fields_ignored` | SimulationConfig 외 나머지는 extra="forbid" 동작 확인 |

### 6.2 test_loader.py

| 테스트 | 설명 |
|--------|------|
| `test_load_valid_yaml` | 유효한 YAML → MatSciConfig |
| `test_load_file_not_found` | 없는 파일 → ConfigNotFoundError |
| `test_load_invalid_yaml` | 잘못된 YAML → ConfigValidationError |
| `test_save_and_load_roundtrip` | save → load → 원본과 동일 |
| `test_check_api_keys_present` | 환경변수 있음 → True |
| `test_check_api_keys_missing` | 환경변수 없음 → False |
| `test_merge_partial_update` | 부분 업데이트 머지 |
| `test_merge_nested_update` | 중첩 필드 머지 |

### 6.3 test_detector.py

| 테스트 | 설명 |
|--------|------|
| `test_detect_one_success` | 설치된 도구 감지 (mock subprocess) |
| `test_detect_one_failure` | 미설치 도구 감지 (returncode != 0) |
| `test_detect_one_timeout` | 타임아웃 처리 |
| `test_detect_all_parallel` | 전체 감지 병렬 실행 (mock) |
| `test_suggest_agents_ml_only` | PyTorch만 → ML Agent 3개 |
| `test_suggest_agents_full` | 전부 설치 → 모든 Agent |
| `test_suggest_agents_minimal` | 아무것도 없음 → core + output만 |
| `test_build_simulation_config` | MLIP 감지 → SimulationConfig 생성 |
| `test_build_ml_config_with_gpu` | CUDA 감지 → gpu 정보 포함 |

---

## 7. 에러 처리 전략

| 상황 | 에러 | 처리 |
|------|------|------|
| YAML 파일 없음 | `ConfigNotFoundError` | CLI에서 "먼저 `matsci-builder init` 실행" 안내 |
| YAML 문법 오류 | `yaml.YAMLError` → `ConfigValidationError` | 에러 위치 표시 |
| Pydantic 검증 실패 | `ValidationError` → `ConfigValidationError` | 어떤 필드가 잘못되었는지 상세 표시 |
| API 키 환경변수 없음 | 경고 로그 | 에러 아님, 경고만 (세션 시작 시 LLM 호출 때 실패) |
| subprocess 타임아웃 | `asyncio.TimeoutError` | 해당 도구 `available=False`, 에러 기록 |
| subprocess 실패 | `returncode != 0` | 해당 도구 `available=False`, stderr 기록 |

---

## 8. 구현 체크리스트

### 파일별 구현 항목

#### schema.py (FR-01, FR-02, FR-08)
- [ ] `LLMProvider` Enum
- [ ] `ToolConfig`, `WandBConfig`, `DataSourceConfig`
- [ ] `LLMConfig` (fallback 포함)
- [ ] `DataConfig`, `DataSourceConfig`
- [ ] `MLIPModelConfig`, `DFTConfig`, `SimulationConfig`
- [ ] `MLConfig`
- [ ] `VectorStoreConfig`, `ResearchCardConfig`, `MemoryConfig`
- [ ] `PDCAConfig`
- [ ] `AgentsConfig`
- [ ] `MatSciConfig` (최상위)

#### loader.py (FR-03, FR-04, FR-05, FR-09, FR-10)
- [ ] `ConfigError`, `ConfigNotFoundError`, `ConfigValidationError`
- [ ] `ConfigLoader.load()`
- [ ] `ConfigLoader.save()`
- [ ] `ConfigLoader.validate()`
- [ ] `ConfigLoader.check_api_keys()`
- [ ] `ConfigLoader.merge()`
- [ ] `_deep_merge()` 헬퍼 함수

#### detector.py (FR-06, FR-07)
- [ ] `ToolDetectionResult` dataclass
- [ ] `EnvironmentDetector.CHECKS` dict
- [ ] `EnvironmentDetector.detect_one()`
- [ ] `EnvironmentDetector.detect_all()`
- [ ] `EnvironmentDetector.suggest_agents()`
- [ ] `EnvironmentDetector.build_simulation_config()`
- [ ] `EnvironmentDetector.build_ml_config()`

#### __init__.py
- [ ] 모든 public 클래스 import 및 `__all__` 정의

#### tests/
- [ ] `test_schema.py` — 8개 테스트
- [ ] `test_loader.py` — 8개 테스트
- [ ] `test_detector.py` — 9개 테스트

---

## 9. 다음 단계

- [ ] Design 승인 → `/pdca do config-system` 으로 구현 시작
- [ ] 구현 순서: schema.py → loader.py → detector.py → __init__.py → tests
- [ ] 완료 후 → `/pdca analyze config-system` 으로 Gap Analysis

---

## 10. 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 1.0 | 2026-02-08 | 최초 작성 |
