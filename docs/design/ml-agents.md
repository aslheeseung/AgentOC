# ML Research Agent 설계

## 1. 개요

ML Research Agent 그룹은 머신러닝 기반 재료과학 연구를 자동화한다. 데이터셋 구축부터 모델 학습, 하이퍼파라미터 최적화, 벤치마크 평가, 능동 학습, 생성 모델까지 연구의 전 과정을 다룬다.

### Agent 목록

| Agent | 파일 | 의존 패키지 | 역할 |
|-------|------|-------------|------|
| DatasetBuilder | `agents/ml/dataset.py` | pymatgen, torch | 데이터셋 구축 (특성 추출, 분할) |
| Training | `agents/ml/training.py` | torch, torch_geometric | GNN/MLP 모델 학습 |
| HPO | `agents/ml/hpo.py` | optuna | 하이퍼파라미터 최적화 |
| Evaluation | `agents/ml/evaluation.py` | matbench | Matbench Discovery 벤치마크 |
| ActiveLearning | `agents/ml/active_learn.py` | torch, (VASP/QE) | DFT ↔ ML 능동 학습 |
| Generative | `agents/ml/generative.py` | torch | 역설계용 생성 모델 |

### 활성화 조건 (config/detector.py)

```python
if results["pytorch"].available:
    agents.ml = ["dataset_builder", "training", "evaluation"]
    if results["optuna"].available:
        agents.ml.append("hpo")
    if results.get("dft_runner") and results["pytorch"].available:
        agents.ml.append("active_learning")
```

- **최소**: PyTorch만 있으면 `dataset_builder`, `training`, `evaluation` 활성화
- **HPO**: Optuna 추가 설치 시 활성화
- **Active Learning**: PyTorch + DFT(VASP/QE) 둘 다 있어야 활성화
- **Generative**: PyTorch 있으면 활성화 가능 (Phase 4에서 구현)

---

## 2. DatasetBuilder Agent (`agents/ml/dataset.py`)

### 역할

구조 데이터와 물성 데이터를 ML 학습에 적합한 형태로 변환한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `load_structures` | CIF/POSCAR/JSON에서 구조 로드 |
| `extract_features` | 구조적 특성 추출 (조성, RDF, 대칭 등) |
| `build_graph_data` | PyG Data 객체 생성 (원자 그래프) |
| `split_dataset` | Train/Val/Test 분할 (랜덤, 조성 기반, 시간 기반) |
| `normalize` | 특성 정규화 |
| `augment` | 데이터 증강 (회전, 변형 등) |

### 워크플로우

```
[입력: 구조 파일들 + 물성 데이터]
    │
    ├── 1. load_structures()
    │     CIF/POSCAR → pymatgen Structure → ASE Atoms
    │
    ├── 2. extract_features()
    │     ├── 조성 특성 (원소별 비율, 전기음성도 등)
    │     ├── 구조 특성 (RDF, 격자 파라미터, 공간군)
    │     └── 그래프 특성 (원자 연결성, 엣지 특성)
    │
    ├── 3. build_graph_data()
    │     Structure → torch_geometric.data.Data
    │     ├── x: 노드 특성 (원자 종류, 전기음성도 등)
    │     ├── edge_index: 엣지 연결 (거리 기반 cutoff)
    │     ├── edge_attr: 엣지 특성 (거리, 각도)
    │     └── y: 타겟 (에너지, 밴드갭 등)
    │
    ├── 4. split_dataset()
    │     └── stratified split (타겟 분포 유지)
    │
    └── 5. 출력: DataLoader 반환
          ├── train_loader
          ├── val_loader
          └── test_loader
```

### 특성 추출 상세

```python
class FeatureExtractor:
    """구조에서 ML 특성 추출"""

    # 노드(원자) 특성
    NODE_FEATURES = [
        "atomic_number",        # 원자 번호
        "electronegativity",    # 전기음성도 (Pauling)
        "atomic_radius",        # 원자 반지름
        "ionization_energy",    # 이온화 에너지
        "electron_affinity",    # 전자 친화도
        "group", "period",      # 주기율표 위치
    ]

    # 엣지 특성
    EDGE_FEATURES = [
        "distance",             # 원자 간 거리
        "diff_electronegativity",  # 전기음성도 차이
    ]

    # 전체 그래프 특성
    GLOBAL_FEATURES = [
        "density",              # 밀도
        "volume_per_atom",      # 원자당 부피
        "space_group_number",   # 공간군 번호
    ]
```

---

## 3. Training Agent (`agents/ml/training.py`)

### 역할

PyTorch + PyG 기반으로 GNN 모델을 학습한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `create_model` | 모델 아키텍처 생성 (GCN, SchNet, DimeNet 등) |
| `train_epoch` | 1 에포크 학습 |
| `train_full` | 전체 학습 루프 (early stopping 포함) |
| `save_checkpoint` | 모델 체크포인트 저장 |
| `load_checkpoint` | 체크포인트 로드 |
| `get_training_curves` | 학습 곡선 데이터 반환 |

### 지원 모델 아키텍처

| 모델 | 클래스 | 특징 | 적합 용도 |
|------|--------|------|-----------|
| GCN | `torch_geometric.nn.GCN` | 가장 기본, 빠름 | 빠른 스크리닝 |
| SchNet | `torch_geometric.nn.SchNet` | 연속 필터, 3D 인식 | 에너지/힘 예측 |
| DimeNet++ | `torch_geometric.nn.DimeNet` | 각도 정보 포함 | 정밀 물성 예측 |
| CGCNN | 커스텀 구현 | 결정 그래프 | 밴드갭, 형성 에너지 |
| MEGNET | 커스텀 구현 | 전역 상태 포함 | 다중 물성 예측 |

### 학습 워크플로우

```
[입력: DataLoader + 모델 설정]
    │
    ├── 1. create_model(architecture, hyperparams)
    │     └── 모델 아키텍처 + 레이어 수 + hidden dim 등
    │
    ├── 2. train_full(model, train_loader, val_loader)
    │     ├── Optimizer: Adam / AdamW
    │     ├── Scheduler: CosineAnnealing / ReduceOnPlateau
    │     ├── Loss: MSE (회귀) / CrossEntropy (분류)
    │     ├── Early Stopping: patience=20, min_delta=1e-4
    │     └── 매 에포크: train_loss, val_loss, metrics 기록
    │
    ├── 3. save_checkpoint(best_model)
    │     └── .matsci-builder/checkpoints/{card_id}/{model_name}.pt
    │
    └── 4. 출력: TrainingResult
          ├── best_model_path
          ├── training_curves (loss, metrics per epoch)
          ├── best_val_loss
          └── training_time
```

### TrainingConfig

```python
@dataclass
class TrainingConfig:
    architecture: str = "schnet"    # 모델 아키텍처
    hidden_channels: int = 128
    num_layers: int = 6
    learning_rate: float = 1e-3
    weight_decay: float = 1e-5
    batch_size: int = 32
    max_epochs: int = 500
    patience: int = 20              # early stopping
    scheduler: str = "cosine"
    loss: str = "mse"
    target: str = "formation_energy"  # 예측 타겟
    gpu: bool = True
```

---

## 4. HPO Agent (`agents/ml/hpo.py`)

### 역할

Optuna를 사용하여 모델의 하이퍼파라미터를 최적화한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `create_study` | Optuna Study 생성 |
| `define_search_space` | 탐색 공간 정의 |
| `run_optimization` | 최적화 실행 (n_trials) |
| `get_best_params` | 최적 파라미터 반환 |
| `get_importance` | 파라미터 중요도 분석 |
| `visualize_study` | 최적화 과정 시각화 |

### 탐색 공간 기본값

```python
DEFAULT_SEARCH_SPACE = {
    "architecture": {
        "type": "categorical",
        "choices": ["schnet", "dimenet", "cgcnn"]
    },
    "hidden_channels": {
        "type": "int",
        "low": 32, "high": 256, "step": 32
    },
    "num_layers": {
        "type": "int",
        "low": 2, "high": 8
    },
    "learning_rate": {
        "type": "float",
        "low": 1e-5, "high": 1e-2, "log": True
    },
    "batch_size": {
        "type": "categorical",
        "choices": [16, 32, 64, 128]
    },
    "weight_decay": {
        "type": "float",
        "low": 1e-6, "high": 1e-3, "log": True
    },
}
```

### HPO 워크플로우

```
[입력: DataLoader + 탐색 공간 + 목표 메트릭]
    │
    ├── 1. create_study(direction="minimize", metric="val_mae")
    │
    ├── 2. run_optimization(n_trials=100)
    │     ├── 각 trial:
    │     │   ├── Optuna가 하이퍼파라미터 제안
    │     │   ├── Training Agent로 학습 (축소 에포크)
    │     │   ├── val_loss 반환
    │     │   └── pruning (MedianPruner)
    │     └── W&B 로깅 (선택적)
    │
    ├── 3. get_best_params()
    │     └── 최적 하이퍼파라미터 세트
    │
    ├── 4. get_importance()
    │     └── 파라미터별 중요도 순위
    │
    └── 5. 출력: HPOResult
          ├── best_params
          ├── best_value
          ├── n_trials
          ├── importance_ranking
          └── study_visualization
```

---

## 5. Evaluation Agent (`agents/ml/evaluation.py`)

### 역할

학습된 모델을 다양한 메트릭과 벤치마크로 평가한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `evaluate_model` | 테스트셋으로 평가 |
| `run_matbench` | Matbench Discovery 벤치마크 실행 |
| `compute_metrics` | 다양한 메트릭 계산 (MAE, RMSE, R2 등) |
| `parity_plot` | 예측 vs 실제 산점도 |
| `error_analysis` | 오차 분석 (원소별, 구조별) |
| `cross_validate` | k-fold 교차 검증 |

### 메트릭

```python
REGRESSION_METRICS = [
    "mae",           # Mean Absolute Error
    "rmse",          # Root Mean Squared Error
    "r2",            # R² Score
    "max_error",     # 최대 오차
    "mape",          # Mean Absolute Percentage Error
]

CLASSIFICATION_METRICS = [
    "accuracy",
    "f1_score",
    "auc_roc",
    "precision",
    "recall",
]
```

### Matbench Discovery 연동

```
[입력: 학습된 모델]
    │
    ├── 1. Matbench 데이터셋 로드
    │     ├── matbench_mp_e_form (형성 에너지)
    │     ├── matbench_mp_gap (밴드갭)
    │     ├── matbench_phonons (포논 주파수)
    │     └── ... (13개 태스크)
    │
    ├── 2. 5-fold 교차 검증
    │
    ├── 3. 리더보드 대비 성능 비교
    │
    └── 4. 출력: BenchmarkResult
          ├── task_scores: dict[str, float]
          ├── leaderboard_rank: int
          └── comparison_chart
```

---

## 6. Active Learning Agent (`agents/ml/active_learn.py`)

### 역할

ML 모델의 불확실성이 높은 데이터에 대해 DFT 계산을 요청하고, 그 결과로 모델을 재학습하는 능동 학습 루프를 관리한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `compute_uncertainty` | 모델 불확실성 계산 (앙상블, MC Dropout) |
| `select_candidates` | 불확실성 기반 다음 계산 대상 선택 |
| `request_dft` | DFT Runner Agent에 계산 요청 |
| `augment_dataset` | DFT 결과를 학습 데이터에 추가 |
| `retrain` | 증강된 데이터로 모델 재학습 |
| `check_convergence` | 능동 학습 수렴 확인 |

### Active Learning 루프

```
┌──────────────────────────────────────────────────────┐
│                                                       │
│   [초기 학습 데이터] → [ML 모델 학습]                 │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  후보 구조 풀       │              │
│                    │  (미계산 구조들)    │              │
│                    └─────────┬─────────┘              │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  불확실성 계산      │              │
│                    │  (앙상블 분산)      │              │
│                    └─────────┬─────────┘              │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  상위 N개 선택      │              │
│                    │  (가장 불확실한)    │              │
│                    └─────────┬─────────┘              │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  DFT 계산 요청     │              │
│                    │  (DFT Runner Agent) │              │
│                    └─────────┬─────────┘              │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  데이터셋 증강      │              │
│                    │  + 모델 재학습      │              │
│                    └─────────┬─────────┘              │
│                              │                        │
│                    ┌─────────▼─────────┐              │
│                    │  수렴 확인          │──► 수렴 → 종료
│                    └─────────┬─────────┘              │
│                              │ 미수렴                  │
│                              └────────────────────────┘
│                                (다음 반복)              │
└──────────────────────────────────────────────────────┘
```

### 불확실성 측정 방법

| 방법 | 설명 | 비용 |
|------|------|------|
| **앙상블 분산** | N개 모델의 예측 분산 | 높음 (N번 추론) |
| **MC Dropout** | Dropout 활성 상태로 M회 추론 | 중간 |
| **Evidential** | 단일 모델로 불확실성 직접 추정 | 낮음 |

### 수렴 기준

```python
@dataclass
class ALConvergenceCriteria:
    max_iterations: int = 20         # 최대 반복 수
    min_improvement: float = 0.01    # MAE 개선 최소값 (meV/atom)
    patience: int = 3                # 개선 없는 연속 반복 허용 수
    max_dft_budget: int = 500        # 최대 DFT 계산 수
```

---

## 7. Generative Agent (`agents/ml/generative.py`)

### 역할

목표 물성을 만족하는 재료 구조를 역설계(inverse design)한다.

### 도구 (Tools)

| Tool | 설명 |
|------|------|
| `train_generator` | 생성 모델 학습 (VAE/Flow/Diffusion) |
| `generate_candidates` | 목표 물성에 맞는 구조 생성 |
| `filter_candidates` | 물리적 타당성 필터링 |
| `rank_candidates` | 생성된 구조 순위 매기기 |
| `validate_with_simulation` | MLIP/DFT로 생성 구조 검증 |

### 지원 생성 모델

| 모델 | 특징 | 적합 용도 |
|------|------|-----------|
| **CVAE** (Conditional VAE) | 조건부 생성, 빠름 | 조성 공간 탐색 |
| **Normalizing Flow** | 정확한 밀도 추정 | 구조 공간 샘플링 |
| **Diffusion** | 고품질 생성 | 3D 구조 생성 |

### 역설계 워크플로우

```
[목표 물성 정의]
    │ 예: "밴드갭 1.5~2.0 eV, 높은 안정성"
    │
    ├── 1. 학습 데이터 준비 (DatasetBuilder)
    │
    ├── 2. 생성 모델 학습
    │
    ├── 3. 조건부 생성 (목표 물성을 조건으로)
    │     └── N개 후보 구조 생성
    │
    ├── 4. 물리적 필터링 (Validator Agent)
    │     ├── 원자 간 최소 거리
    │     ├── 전하 균형
    │     └── 안정성 기준
    │
    ├── 5. MLIP 스크리닝 (MLIP Runner Agent)
    │     └── 빠른 에너지/안정성 계산
    │
    ├── 6. 상위 후보 DFT 검증 (DFT Runner Agent, 선택적)
    │
    └── 7. 출력: GenerationResult
          ├── candidates: list[Structure]
          ├── predicted_properties: dict
          └── validation_results
```

---

## 8. ML Agent 간 협업 패턴

### 패턴 1: 표준 ML 파이프라인

```
DatasetBuilder → Training → Evaluation
```

### 패턴 2: HPO 포함 파이프라인

```
DatasetBuilder → HPO(Training × N) → Training(best) → Evaluation
```

### 패턴 3: Active Learning 파이프라인

```
DatasetBuilder → Training → ActiveLearning ⟷ DFTRunner → Evaluation
```

### 패턴 4: 역설계 파이프라인

```
DatasetBuilder → Training → Generative → Validator → MLIPRunner
```

### DAG 예시 (Planner가 생성)

```
연구자: "밴드갭 2.0 eV인 페로브스카이트를 찾아줘"
    │
    ▼
[Planner] → DAG:
    ┌─────────────────┐
    │ DataScout        │ Materials Project에서 페로브스카이트 구조 수집
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ DatasetBuilder   │ 구조 → PyG 그래프 데이터
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ HPO(Training)    │ SchNet/CGCNN 모델 HPO (밴드갭 예측)
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ Training(best)   │ 최적 파라미터로 학습
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ Evaluation       │ Matbench 벤치마크 + 테스트셋 평가
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ Generative       │ 밴드갭 2.0 eV 조건부 생성
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ Validator        │ 생성 구조 물리적 타당성 검증
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ MLIP Runner      │ 안정성 계산 (MACE)
    └─────────────────┘
```

---

## 9. 에러 처리 및 Fallback

| 에러 상황 | Fallback 전략 |
|-----------|---------------|
| GPU 메모리 부족 | batch_size 절반으로 줄이고 재시도 |
| CUDA 에러 | CPU fallback (느리지만 동작) |
| 모델 학습 발산 | learning_rate 10배 감소 후 재시도 |
| Optuna pruning 과다 | 탐색 공간 축소 후 재실행 |
| DFT 계산 실패 (AL) | 해당 구조 스킵, 다음 후보로 대체 |
| 생성 모델 품질 낮음 | 학습 데이터 증강 또는 모델 변경 |

---

## 10. 구현 우선순위

```
Phase 3 (필수):
  1. dataset.py      — 데이터 파이프라인이 모든 ML의 기반
  2. training.py     — 모델 학습 핵심
  3. evaluation.py   — 결과 평가

Phase 4 (고급):
  4. hpo.py          — Optuna 연동
  5. active_learn.py — DFT↔ML 루프
  6. generative.py   — 역설계 (가장 마지막)
```
