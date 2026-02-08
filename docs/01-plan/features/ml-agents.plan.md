# [Plan] ml-agents

- **Feature**: F11 ml-agents
- **Phase**: Phase 3 (Domain Agents)
- **Dependencies**: F08 core-agents, F10 simulation-agents
- **Modules**: dataset.py, training.py, evaluation.py, hpo.py, active_learn.py, generative.py

---

## 1. Overview

6개 ML Agent를 구현한다:
- **DatasetBuilderAgent**: 데이터셋 구축 (Feature 엔지니어링)
- **TrainingAgent**: PyTorch+PyG 모델 학습
- **EvaluationAgent**: 평가 + Matbench 벤치마크
- **HPOAgent**: Optuna 기반 하이퍼파라미터 최적화
- **ActiveLearningAgent**: DFT↔ML Active Learning 루프
- **GenerativeAgent**: 생성 모델 (역설계)

## 2. Functional Requirements

### FR-01 ~ FR-04: DatasetBuilderAgent
| ID | 요구사항 |
|----|---------|
| FR-01 | BaseAgent 상속, name="dataset_builder", category="ml" |
| FR-02 | execute() action: "build_dataset", "add_features", "split_data" |
| FR-03 | build_dataset(sources, target_property) — 데이터셋 구축 |
| FR-04 | split_data(dataset_id, ratios) — train/val/test 분할 |

### FR-05 ~ FR-08: TrainingAgent
| ID | 요구사항 |
|----|---------|
| FR-05 | BaseAgent 상속, name="training", category="ml" |
| FR-06 | execute() action: "train_model", "load_model", "predict" |
| FR-07 | train_model(dataset_id, model_type, params) — 학습 |
| FR-08 | predict(model_id, structures) — 예측 |

### FR-09 ~ FR-12: EvaluationAgent
| ID | 요구사항 |
|----|---------|
| FR-09 | BaseAgent 상속, name="evaluation", category="ml" |
| FR-10 | execute() action: "evaluate_model", "run_benchmark" |
| FR-11 | evaluate_model(model_id, dataset_id, metrics) — 평가 |
| FR-12 | run_benchmark(model_id, benchmark) — Matbench 벤치마크 |

### FR-13 ~ FR-15: HPOAgent
| ID | 요구사항 |
|----|---------|
| FR-13 | BaseAgent 상속, name="hpo", category="ml" |
| FR-14 | execute() action: "optimize", "get_best_params" |
| FR-15 | optimize(model_type, dataset_id, n_trials, search_space) — HPO |

### FR-16 ~ FR-18: ActiveLearningAgent
| ID | 요구사항 |
|----|---------|
| FR-16 | BaseAgent 상속, name="active_learning", category="ml" |
| FR-17 | execute() action: "run_al_cycle", "select_candidates" |
| FR-18 | run_al_cycle(model_id, pool, n_select, strategy) — AL 루프 |

### FR-19 ~ FR-21: GenerativeAgent
| ID | 요구사항 |
|----|---------|
| FR-19 | BaseAgent 상속, name="generative", category="ml" |
| FR-20 | execute() action: "generate_structures", "optimize_property" |
| FR-21 | generate_structures(target_property, n_samples, constraints) — 생성 |

### FR-22 ~ FR-24: 패키지 + 등록
| ID | 요구사항 |
|----|---------|
| FR-22 | agents/ml/__init__.py에서 6개 Agent export |
| FR-23 | AGENT_CLASS_MAP에 6개 Agent 등록 |
| FR-24 | 테스트 6개 파일 |

## 3. Test Plan

| 테스트 파일 | 항목 수 |
|------------|---------|
| test_dataset.py | 6 |
| test_training.py | 6 |
| test_evaluation.py | 6 |
| test_hpo.py | 5 |
| test_active_learn.py | 5 |
| test_generative.py | 5 |
| **Total** | **33** |
