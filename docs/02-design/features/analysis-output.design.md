# [Design] analysis-output

- **Feature**: F12 analysis-output
- **Date**: 2026-02-08

---

## 1. File Structure

```
src/matsci_builder/agents/analysis/
├── __init__.py          # 2 Agent export + AGENT_CLASS_MAP
├── property.py          # PropertyAnalyzerAgent
└── validator.py         # ValidatorAgent

src/matsci_builder/agents/output/
├── __init__.py          # 1 Agent export + AGENT_CLASS_MAP
└── report.py            # ReportWriterAgent

src/matsci_builder/knowledge/
├── __init__.py          # load_knowledge() 유틸리티
├── mlip_models.yaml     # 6개 MLIP 모델 DB
├── validation_rules.yaml # 물리 검증 규칙
├── element_properties.yaml # 원소별 물성
└── benchmarks.yaml      # Matbench Discovery

tests/test_agents/test_analysis/
├── __init__.py
├── test_property.py     # 6 tests
└── test_validator.py    # 7 tests

tests/test_agents/test_output/
├── __init__.py
└── test_report.py       # 5 tests

tests/test_knowledge/
├── __init__.py
└── test_knowledge.py    # 5 tests
```

## 2. Class Design

### 2.1 PropertyAnalyzerAgent (property.py)

```python
class PropertyAnalyzerAgent(BaseAgent):
    name = "property_analyzer"
    description = "물성을 분석한다 (RDF, MSD, 포논 등)"
    category = "analysis"

    def _register_tools(self) -> None:
        # analyze_rdf, analyze_msd, compute_property 도구 등록

    async def execute(self, action, payload) -> dict:
        # "analyze_rdf" | "analyze_msd" | "compute_property"

    async def analyze_rdf(self, trajectory: list[dict], r_max: float = 10.0,
                         n_bins: int = 100) -> dict:
        # Returns {"r_max", "n_bins", "rdf_data", "status"}

    async def analyze_msd(self, trajectory: list[dict]) -> dict:
        # Returns {"timesteps", "msd_data", "diffusion_coefficient", "status"}

    async def compute_property(self, structure_dict: dict, property_name: str) -> dict:
        # Returns {"property_name", "value", "unit", "status"}
```

### 2.2 ValidatorAgent (validator.py)

```python
class ValidatorAgent(BaseAgent):
    name = "validator"
    description = "물리적 타당성을 검증한다"
    category = "analysis"

    def _register_tools(self) -> None:
        # validate_structure, validate_energy, validate_forces 도구 등록

    async def execute(self, action, payload) -> dict:
        # "validate_structure" | "validate_energy" | "validate_forces"

    async def validate_structure(self, structure_dict: dict) -> dict:
        # Returns {"valid", "checks": [...], "warnings": [...], "status"}

    async def validate_energy(self, energy: float, formula: str,
                             reference: str | None = None) -> dict:
        # Returns {"valid", "energy", "formula", "range", "status"}

    async def validate_forces(self, forces: list[list[float]],
                             threshold: float = 50.0) -> dict:
        # Returns {"valid", "max_force", "threshold", "num_exceeded", "status"}
```

### 2.3 ReportWriterAgent (report.py)

```python
class ReportWriterAgent(BaseAgent):
    name = "report_writer"
    description = "연구 보고서를 생성한다"
    category = "output"

    def _register_tools(self) -> None:
        # generate_report, generate_summary 도구 등록

    async def execute(self, action, payload) -> dict:
        # "generate_report" | "generate_summary"

    async def generate_report(self, card_id: str,
                             sections: list[str] | None = None) -> dict:
        # Returns {"card_id", "sections", "content", "format", "status"}

    async def generate_summary(self, card_id: str) -> dict:
        # Returns {"card_id", "summary", "status"}
```

### 2.4 Knowledge Base (knowledge/)

```python
# knowledge/__init__.py
def load_knowledge(name: str) -> dict:
    """YAML 지식 파일을 로드한다."""

def list_knowledge() -> list[str]:
    """사용 가능한 지식 파일 목록."""
```

### 2.5 __init__.py 등록

```python
# agents/analysis/__init__.py
AGENT_CLASS_MAP.update({
    "property_analyzer": PropertyAnalyzerAgent,
    "validator": ValidatorAgent,
})

# agents/output/__init__.py
AGENT_CLASS_MAP.update({
    "report_writer": ReportWriterAgent,
})
```

## 3. Knowledge YAML Specs

### mlip_models.yaml
- 6 models: mace-mp-0, chgnet, severnet, m3gnet, mattersim, orb
- Fields: name, type, elements, training_data, energy_mae, force_mae, best_for, gpu_required

### validation_rules.yaml
- Categories: structure, energy, forces, stress
- Per-rule: name, description, check_type, threshold, unit

### element_properties.yaml
- ~20 common elements: H, C, N, O, Si, Fe, Cu, Al, Ti, ...
- Fields: symbol, name, atomic_number, atomic_mass, electronegativity, covalent_radius

### benchmarks.yaml
- Matbench Discovery tasks
- Fields: name, description, target, units, dataset_size, metric

## 4. Test Specifications (23 tests)

### test_property.py (6)
| ID | Test |
|----|------|
| TP-01 | test_agent_name |
| TP-02 | test_agent_category |
| TP-03 | test_analyze_rdf |
| TP-04 | test_analyze_msd |
| TP-05 | test_compute_property |
| TP-06 | test_execute_unknown_action |

### test_validator.py (7)
| ID | Test |
|----|------|
| TV-01 | test_agent_name |
| TV-02 | test_agent_category |
| TV-03 | test_validate_structure_valid |
| TV-04 | test_validate_structure_invalid |
| TV-05 | test_validate_energy |
| TV-06 | test_validate_forces |
| TV-07 | test_execute_unknown_action |

### test_report.py (5)
| ID | Test |
|----|------|
| TR-01 | test_agent_name |
| TR-02 | test_agent_category |
| TR-03 | test_generate_report |
| TR-04 | test_generate_summary |
| TR-05 | test_execute_unknown_action |

### test_knowledge.py (5)
| ID | Test |
|----|------|
| TK-01 | test_load_mlip_models |
| TK-02 | test_load_validation_rules |
| TK-03 | test_load_element_properties |
| TK-04 | test_load_benchmarks |
| TK-05 | test_list_knowledge |

## 5. Design Checklist

| # | Category | Count |
|---|----------|-------|
| 1 | property.py (class + 4 methods) | 5 |
| 2 | validator.py (class + 5 methods) | 6 |
| 3 | report.py (class + 4 methods) | 5 |
| 4 | knowledge/__init__.py (2 functions) | 2 |
| 5 | 4 YAML files | 4 |
| 6 | analysis/__init__.py + output/__init__.py | 4 |
| 7 | test_property.py (6) | 6 |
| 8 | test_validator.py (7) | 7 |
| 9 | test_report.py (5) | 5 |
| 10 | test_knowledge.py (5) | 5 |
| | **Total** | **49** |
