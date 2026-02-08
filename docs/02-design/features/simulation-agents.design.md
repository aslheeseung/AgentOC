# [Design] simulation-agents

- **Feature**: F10 simulation-agents
- **Date**: 2026-02-08

---

## 1. File Structure

```
src/matsci_builder/agents/simulation/
├── __init__.py          # 3 Agent export + AGENT_CLASS_MAP 등록
├── mlip_runner.py       # MLIPRunnerAgent
├── structure.py         # StructureBuilderAgent
└── dft_runner.py        # DFTRunnerAgent

tests/test_agents/test_simulation/
├── __init__.py
├── test_mlip_runner.py  # 7 tests
├── test_structure.py    # 7 tests
└── test_dft_runner.py   # 6 tests
```

## 2. Class Design

### 2.1 MLIPRunnerAgent (mlip_runner.py)

```python
SUPPORTED_MODELS = ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"]

class MLIPRunnerAgent(BaseAgent):
    name = "mlip_runner"
    description = "MLIP 기반 MD 시뮬레이션과 에너지 계산을 실행한다"
    category = "simulation"

    def _register_tools(self) -> None:
        # run_md, single_point, optimize 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "run_md" | "single_point" | "optimize"

    async def run_md(self, structure_dict: dict, model: str = "mace",
                     steps: int = 1000, temperature: float = 300.0,
                     timestep: float = 1.0) -> dict:
        # Returns {"model", "steps", "temperature", "trajectory_length", "energies", "status"}

    async def single_point(self, structure_dict: dict, model: str = "mace") -> dict:
        # Returns {"model", "energy", "forces_shape", "stress_shape", "status"}

    async def optimize(self, structure_dict: dict, model: str = "mace",
                      fmax: float = 0.05) -> dict:
        # Returns {"model", "fmax", "converged", "final_energy", "steps", "status"}
```

### 2.2 StructureBuilderAgent (structure.py)

```python
class StructureBuilderAgent(BaseAgent):
    name = "structure_builder"
    description = "초셀, 결함, 슬랩 등 구조를 생성한다"
    category = "simulation"

    def _register_tools(self) -> None:
        # build_supercell, create_defect, create_slab, apply_doping 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "build_supercell" | "create_defect" | "create_slab" | "apply_doping"

    async def build_supercell(self, structure_dict: dict,
                              scaling_matrix: list[int]) -> dict:
        # Returns {"original_sites", "supercell_sites", "scaling_matrix", "status"}

    async def create_defect(self, structure_dict: dict,
                            defect_type: str = "vacancy",
                            site_index: int = 0) -> dict:
        # Returns {"defect_type", "site_index", "original_sites", "new_sites", "status"}

    async def create_slab(self, structure_dict: dict,
                          miller_index: list[int],
                          min_thickness: float = 10.0) -> dict:
        # Returns {"miller_index", "min_thickness", "slab_sites", "status"}

    async def apply_doping(self, structure_dict: dict,
                           dopant: str, site_index: int = 0) -> dict:
        # Returns {"dopant", "site_index", "original_species", "new_species", "status"}
```

### 2.3 DFTRunnerAgent (dft_runner.py)

```python
SUPPORTED_CODES = ["vasp", "quantum_espresso"]

class DFTRunnerAgent(BaseAgent):
    name = "dft_runner"
    description = "DFT 계산을 실행하고 결과를 수집한다"
    category = "simulation"

    def _register_tools(self) -> None:
        # run_calculation, check_status 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "run_calculation" | "check_status"

    async def run_calculation(self, structure_dict: dict,
                             code: str = "vasp",
                             params: dict | None = None) -> dict:
        # Returns {"job_id", "code", "params", "status"}

    async def check_status(self, job_id: str) -> dict:
        # Returns {"job_id", "status", "progress"}
```

### 2.4 agents/simulation/__init__.py

```python
from matsci_builder.core.registry import AGENT_CLASS_MAP
from .mlip_runner import MLIPRunnerAgent
from .structure import StructureBuilderAgent
from .dft_runner import DFTRunnerAgent

__all__ = ["MLIPRunnerAgent", "StructureBuilderAgent", "DFTRunnerAgent"]

AGENT_CLASS_MAP.update({
    "mlip_runner": MLIPRunnerAgent,
    "structure_builder": StructureBuilderAgent,
    "dft_runner": DFTRunnerAgent,
})
```

## 3. Test Specifications

### test_mlip_runner.py (7 tests)
| ID | Test | Description |
|----|------|-------------|
| TM-01 | test_agent_name | name="mlip_runner" |
| TM-02 | test_agent_category | category="simulation" |
| TM-03 | test_execute_run_md | execute("run_md") |
| TM-04 | test_run_md_returns_dict | trajectory 포함 dict |
| TM-05 | test_single_point | energy 포함 결과 |
| TM-06 | test_optimize | convergence 정보 |
| TM-07 | test_execute_unknown_action | error 반환 |

### test_structure.py (7 tests)
| ID | Test | Description |
|----|------|-------------|
| TS-01 | test_agent_name | name="structure_builder" |
| TS-02 | test_agent_category | category="simulation" |
| TS-03 | test_build_supercell | 초셀 생성 |
| TS-04 | test_create_defect | 결함 생성 |
| TS-05 | test_create_slab | 슬랩 생성 |
| TS-06 | test_apply_doping | 도핑 |
| TS-07 | test_execute_unknown_action | error 반환 |

### test_dft_runner.py (6 tests)
| ID | Test | Description |
|----|------|-------------|
| TR-01 | test_agent_name | name="dft_runner" |
| TR-02 | test_agent_category | category="simulation" |
| TR-03 | test_execute_run_calculation | 계산 실행 |
| TR-04 | test_run_calculation_returns_dict | job_id 포함 dict |
| TR-05 | test_check_status | 상태 확인 |
| TR-06 | test_execute_unknown_action | error 반환 |

## 4. Design Checklist (50 items)

| # | Category | Item | Count |
|---|----------|------|-------|
| 1 | mlip_runner.py | class + 5 methods | 6 |
| 2 | structure.py | class + 6 methods | 7 |
| 3 | dft_runner.py | class + 4 methods | 5 |
| 4 | __init__.py | 3 exports + AGENT_CLASS_MAP | 4 |
| 5 | test_mlip_runner.py | 7 tests | 7 |
| 6 | test_structure.py | 7 tests | 7 |
| 7 | test_dft_runner.py | 6 tests | 6 |
| | **Total** | | **42** |
