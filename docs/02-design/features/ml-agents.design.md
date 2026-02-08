# [Design] ml-agents

- **Feature**: F11 ml-agents
- **Date**: 2026-02-08

---

## 1. File Structure

```
src/matsci_builder/agents/ml/
├── __init__.py          # 6 Agent export + AGENT_CLASS_MAP 등록
├── dataset.py           # DatasetBuilderAgent
├── training.py          # TrainingAgent
├── evaluation.py        # EvaluationAgent
├── hpo.py               # HPOAgent
├── active_learn.py      # ActiveLearningAgent
└── generative.py        # GenerativeAgent

tests/test_agents/test_ml/
├── __init__.py
├── test_dataset.py      # 6 tests
├── test_training.py     # 6 tests
├── test_evaluation.py   # 6 tests
├── test_hpo.py          # 5 tests
├── test_active_learn.py # 5 tests
└── test_generative.py   # 5 tests
```

## 2. Class Design

### 2.1 DatasetBuilderAgent (dataset.py)

```python
class DatasetBuilderAgent(BaseAgent):
    name = "dataset_builder"
    description = "데이터셋을 구축하고 feature 엔지니어링을 수행한다"
    category = "ml"

    def _register_tools(self) -> None:
        # build_dataset, add_features, split_data 도구 등록

    async def execute(self, action, payload) -> dict:
    async def build_dataset(self, sources: list[str], target_property: str) -> dict:
        # Returns {"dataset_id", "sources", "target_property", "num_samples", "status"}
    async def add_features(self, dataset_id: str, feature_types: list[str]) -> dict:
        # Returns {"dataset_id", "feature_types", "num_features", "status"}
    async def split_data(self, dataset_id: str, ratios: list[float] | None = None) -> dict:
        # Returns {"dataset_id", "splits", "status"}
```

### 2.2 TrainingAgent (training.py)

```python
class TrainingAgent(BaseAgent):
    name = "training"
    description = "GNN/ML 모델을 학습한다"
    category = "ml"

    def _register_tools(self) -> None:
    async def execute(self, action, payload) -> dict:
    async def train_model(self, dataset_id: str, model_type: str = "gnn",
                         params: dict | None = None) -> dict:
        # Returns {"model_id", "model_type", "dataset_id", "epochs", "final_loss", "status"}
    async def load_model(self, model_id: str) -> dict:
        # Returns {"model_id", "model_type", "status"}
    async def predict(self, model_id: str, structures: list[dict]) -> dict:
        # Returns {"model_id", "predictions", "num_structures", "status"}
```

### 2.3 EvaluationAgent (evaluation.py)

```python
class EvaluationAgent(BaseAgent):
    name = "evaluation"
    description = "모델을 평가하고 벤치마크를 실행한다"
    category = "ml"

    def _register_tools(self) -> None:
    async def execute(self, action, payload) -> dict:
    async def evaluate_model(self, model_id: str, dataset_id: str,
                            metrics: list[str] | None = None) -> dict:
        # Returns {"model_id", "dataset_id", "metrics", "status"}
    async def run_benchmark(self, model_id: str, benchmark: str = "matbench") -> dict:
        # Returns {"model_id", "benchmark", "results", "status"}
```

### 2.4 HPOAgent (hpo.py)

```python
class HPOAgent(BaseAgent):
    name = "hpo"
    description = "Optuna 기반 하이퍼파라미터 최적화를 실행한다"
    category = "ml"

    def _register_tools(self) -> None:
    async def execute(self, action, payload) -> dict:
    async def optimize(self, model_type: str, dataset_id: str,
                      n_trials: int = 50, search_space: dict | None = None) -> dict:
        # Returns {"study_id", "model_type", "dataset_id", "n_trials", "best_params", "best_value", "status"}
    async def get_best_params(self, study_id: str) -> dict:
        # Returns {"study_id", "best_params", "best_value", "status"}
```

### 2.5 ActiveLearningAgent (active_learn.py)

```python
class ActiveLearningAgent(BaseAgent):
    name = "active_learning"
    description = "DFT↔ML Active Learning 루프를 실행한다"
    category = "ml"

    def _register_tools(self) -> None:
    async def execute(self, action, payload) -> dict:
    async def run_al_cycle(self, model_id: str, pool: list[dict],
                          n_select: int = 10, strategy: str = "uncertainty") -> dict:
        # Returns {"model_id", "strategy", "n_select", "selected_indices", "cycle", "status"}
    async def select_candidates(self, model_id: str, pool: list[dict],
                               n_select: int = 10, strategy: str = "uncertainty") -> dict:
        # Returns {"n_select", "strategy", "selected_indices", "scores", "status"}
```

### 2.6 GenerativeAgent (generative.py)

```python
class GenerativeAgent(BaseAgent):
    name = "generative"
    description = "재료 구조를 생성하고 역설계한다"
    category = "ml"

    def _register_tools(self) -> None:
    async def execute(self, action, payload) -> dict:
    async def generate_structures(self, target_property: str,
                                 n_samples: int = 10,
                                 constraints: dict | None = None) -> dict:
        # Returns {"target_property", "n_samples", "structures", "status"}
    async def optimize_property(self, structure_dict: dict,
                               target_property: str,
                               target_value: float) -> dict:
        # Returns {"target_property", "target_value", "optimized_structure", "predicted_value", "status"}
```

### 2.7 agents/ml/__init__.py

```python
from matsci_builder.core.registry import AGENT_CLASS_MAP
from .dataset import DatasetBuilderAgent
from .training import TrainingAgent
from .evaluation import EvaluationAgent
from .hpo import HPOAgent
from .active_learn import ActiveLearningAgent
from .generative import GenerativeAgent

__all__ = [...]

AGENT_CLASS_MAP.update({
    "dataset_builder": DatasetBuilderAgent,
    "training": TrainingAgent,
    "evaluation": EvaluationAgent,
    "hpo": HPOAgent,
    "active_learning": ActiveLearningAgent,
    "generative": GenerativeAgent,
})
```

## 3. Test Specifications (33 tests)

### test_dataset.py (6)
| ID | Test |
|----|------|
| TD-01 | test_agent_name |
| TD-02 | test_agent_category |
| TD-03 | test_build_dataset |
| TD-04 | test_add_features |
| TD-05 | test_split_data |
| TD-06 | test_execute_unknown_action |

### test_training.py (6)
| ID | Test |
|----|------|
| TT-01 | test_agent_name |
| TT-02 | test_agent_category |
| TT-03 | test_train_model |
| TT-04 | test_load_model |
| TT-05 | test_predict |
| TT-06 | test_execute_unknown_action |

### test_evaluation.py (6)
| ID | Test |
|----|------|
| TE-01 | test_agent_name |
| TE-02 | test_agent_category |
| TE-03 | test_evaluate_model |
| TE-04 | test_run_benchmark |
| TE-05 | test_evaluate_with_metrics |
| TE-06 | test_execute_unknown_action |

### test_hpo.py (5)
| ID | Test |
|----|------|
| TH-01 | test_agent_name |
| TH-02 | test_agent_category |
| TH-03 | test_optimize |
| TH-04 | test_get_best_params |
| TH-05 | test_execute_unknown_action |

### test_active_learn.py (5)
| ID | Test |
|----|------|
| TA-01 | test_agent_name |
| TA-02 | test_agent_category |
| TA-03 | test_run_al_cycle |
| TA-04 | test_select_candidates |
| TA-05 | test_execute_unknown_action |

### test_generative.py (5)
| ID | Test |
|----|------|
| TG-01 | test_agent_name |
| TG-02 | test_agent_category |
| TG-03 | test_generate_structures |
| TG-04 | test_optimize_property |
| TG-05 | test_execute_unknown_action |

## 4. Design Checklist

| # | Category | Count |
|---|----------|-------|
| 1 | dataset.py (class + 4 methods) | 5 |
| 2 | training.py (class + 5 methods) | 6 |
| 3 | evaluation.py (class + 4 methods) | 5 |
| 4 | hpo.py (class + 4 methods) | 5 |
| 5 | active_learn.py (class + 4 methods) | 5 |
| 6 | generative.py (class + 4 methods) | 5 |
| 7 | __init__.py (6 exports + MAP) | 7 |
| 8 | 6 test files (33 tests) | 33 |
| | **Total** | **71** |
