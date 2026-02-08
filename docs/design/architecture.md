# MatSci Research Agent Builder — 시스템 아키텍처

## 1. 개요

MatSci Research Agent Builder는 재료과학 연구자가 자연어로 질문하면, 자동으로 에이전트를 조합하여 **문헌조사 → 모델선택 → 구조준비 → 시뮬레이션 → 분석 → 검증 → 보고서** 파이프라인을 실행하는 Multi-Agent 시스템이다.

### 핵심 차별점

`matsci-builder init` CLI가 연구자의 환경(설치된 MLIP, DFT, ML 프레임워크, 데이터소스)을 **자동 감지**하고, 그에 맞는 Agent만 **선택적으로 빌드**한다. 모든 도구가 설치되지 않아도 사용 가능한 도구만으로 최적의 파이프라인을 구성한다.

### 설계 원칙

| 원칙 | 설명 |
|------|------|
| **Config-Driven** | YAML 설정 파일이 시스템의 모든 동작을 결정한다 |
| **Async-First** | 모든 Agent 실행은 async/await 기반이다 |
| **Graceful Degradation** | Agent 실패 시 대체 Agent로 fallback한다 |
| **환경 적응형** | 설치된 도구만으로 Agent를 구성한다 |
| **PDCA 연구 사이클** | 반복적 가설-실험-검증 사이클을 체계적으로 관리한다 |

---

## 2. 기술 스택

```
┌─────────────────────────────────────────────────────────┐
│  CLI Layer: typer + rich                                │
├─────────────────────────────────────────────────────────┤
│  LLM Layer: Anthropic Claude (primary)                  │
│             OpenAI (fallback) / Ollama (local)          │
├─────────────────────────────────────────────────────────┤
│  Agent Layer: BaseAgent + AgentRegistry                 │
│    Core: PM, Planner, Router, Builder                   │
│    Domain: Data, Simulation, ML, Analysis, Output       │
├─────────────────────────────────────────────────────────┤
│  Memory Layer: Working (RAM) / Session (SQLite)         │
│                Long-term (ChromaDB + SQLite)            │
├─────────────────────────────────────────────────────────┤
│  PDCA Engine: PDCACycleEngine + Hypothesis Manager      │
├─────────────────────────────────────────────────────────┤
│  Materials Science: pymatgen, ASE, MACE, CHGNet, ...    │
│  ML: PyTorch, PyG, Optuna                               │
│  Infra: NetworkX (DAG), matplotlib/plotly (Viz)         │
└─────────────────────────────────────────────────────────┘
```

### 주요 의존성

| 카테고리 | 패키지 | 용도 |
|----------|--------|------|
| Config | `pydantic>=2.0`, `pyyaml>=6.0` | 설정 스키마 검증, YAML 파싱 |
| CLI | `typer>=0.12`, `rich>=13.0` | CLI 인터페이스, 리치 출력 |
| Logging | `structlog>=24.0` | 구조화된 로깅 |
| LLM | `anthropic>=0.40`, `openai>=1.0` | LLM API 호출 |
| Memory | `chromadb>=0.5`, `aiosqlite>=0.20` | 벡터 스토어, 비동기 SQLite |
| DAG | `networkx>=3.0` | 태스크 DAG 관리 |
| MatSci | `pymatgen>=2024.1`, `ase>=3.23` | 구조 조작, 시뮬레이션 |
| ML (optional) | `torch>=2.0`, `torch_geometric>=2.5`, `optuna>=3.0` | ML 학습, GNN, HPO |

---

## 3. 시스템 아키텍처 다이어그램

```
                          ┌──────────────┐
                          │   연구자      │
                          │ (자연어 질문) │
                          └──────┬───────┘
                                 │
                          ┌──────▼───────┐
                          │   CLI (typer) │
                          │   main.py     │
                          └──────┬───────┘
                                 │
                    ┌────────────▼────────────┐
                    │    SessionManager       │
                    │  (startup / shutdown)   │
                    └────────────┬────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                   │
     ┌────────▼────────┐ ┌──────▼───────┐  ┌───────▼───────┐
     │  ConfigLoader   │ │ LLMProvider  │  │ MemoryManager │
     │  (YAML → Config)│ │ (Claude/GPT) │  │ (3-tier)      │
     └────────┬────────┘ └──────┬───────┘  └───────┬───────┘
              │                  │                   │
              └──────────────────┼───────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    AgentRegistry        │
                    │  (Config → Agent 빌드)  │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
   ┌─────▼─────┐         ┌──────▼──────┐         ┌──────▼──────┐
   │ Core Agents│         │Domain Agents│         │Output Agents│
   │            │         │             │         │             │
   │ PM         │◄────────│ Literature  │         │ Report      │
   │ Planner    │────────►│ DataScout   │         │ Writer      │
   │ Router     │         │ MLIP Runner │         └─────────────┘
   │ Builder    │         │ DFT Runner  │
   └─────┬─────┘         │ Structure   │
         │               │ ML Training │
         │               │ ML Eval     │
         │               │ Property    │
         │               │ Validator   │
         │               └─────────────┘
         │
   ┌─────▼─────┐
   │ PDCA Engine│
   │ (상태 머신)│
   └───────────┘
```

---

## 4. 핵심 컴포넌트 상세

### 4.1 Config 시스템 (`config/`)

시스템의 모든 동작은 `matsci-builder.yaml` 설정 파일에 의해 결정된다.

```
config/
├── schema.py      # Pydantic v2 스키마 정의 (MatSciConfig)
├── loader.py      # YAML 로드/저장/검증
└── detector.py    # 환경 자동 감지 (EnvironmentDetector)
```

**흐름:**
1. `matsci-builder init` → `EnvironmentDetector`가 설치된 도구 감지
2. 감지 결과를 기반으로 `AgentsConfig` 자동 생성
3. `ConfigLoader`가 `matsci-builder.yaml`로 저장
4. 이후 세션마다 이 YAML을 로드하여 Agent 빌드

**MatSciConfig 구조:**

```
MatSciConfig (최상위)
├── project_name: str
├── version: str
├── llm: LLMConfig
│   ├── provider: LLMProvider (anthropic/openai/ollama)
│   ├── model: str
│   ├── api_key_env: str (환경변수 이름, 키 자체는 저장 안함)
│   └── fallback: Optional[LLMConfig]
├── data: DataConfig
├── simulation: SimulationConfig
│   ├── mlip: dict[str, MLIPModelConfig]
│   ├── dft: dict[str, DFTConfig]
│   └── md: dict[str, ToolConfig]
├── ml: MLConfig
│   ├── pytorch, pyg, cuda, gpus
│   ├── optuna, wandb, matbench
│   └── ...
├── memory: MemoryConfig
│   ├── vector_store: VectorStoreConfig
│   ├── research_cards: ResearchCardConfig
│   └── 경로 설정들
├── pdca: PDCAConfig
│   ├── auto_mode: bool
│   ├── max_iterations: int
│   └── human_checkpoints: list[str]
└── agents: AgentsConfig
    ├── core: list[str]       # 항상 활성 (pm, planner, router, builder)
    ├── data: list[str]       # 환경에 따라 선택적
    ├── simulation: list[str]
    ├── ml: list[str]
    ├── analysis: list[str]
    ├── experiment: list[str]
    └── output: list[str]
```

### 4.2 Agent 시스템 (`core/` + `agents/`)

#### BaseAgent — 모든 Agent의 추상 기본 클래스

```python
class BaseAgent(ABC):
    name: str           # "mlip_runner" 등
    description: str    # Router가 참고하는 Agent 설명
    category: str       # "core", "simulation", "ml" 등

    # 주입받는 의존성
    llm: LLMProvider
    config: MatSciConfig
    memory: MemoryStore
    tools: ToolRegistry

    # 핵심 메서드
    _register_tools()   # 추상: 각 Agent가 자기 도구 등록
    execute(message)    # 추상: 메시지 받아 처리 → 결과 반환
    call_llm(prompt)    # LLM 호출 (도구 사용 포함)
    get_capabilities()  # Router가 참고할 역량 정보
```

#### AgentRegistry — Config 기반 Agent 인스턴스 관리

- `build_all()`: Config의 `agents` 섹션에 있는 Agent만 생성
- `get(name)`: Agent 조회
- `register(name, agent)`: 런타임에 Builder Agent가 새 Agent 추가
- `list_available()`: Router가 참고할 전체 Agent 역량 목록

#### Agent 카테고리

| 카테고리 | Agent | 역할 |
|----------|-------|------|
| **Core** (항상 활성) | PM | PDCA 사이클 관리, Research Card 추적 |
| | Planner | 자연어 → NetworkX DAG 변환 |
| | Router | 태스크 → Agent 배정 (역량 기반 매칭) |
| | Builder | 런타임에 동적 Agent 생성 |
| **Data** | Literature | arXiv, Semantic Scholar 논문 검색 |
| | DataScout | Materials Project, AFLOW 데이터 검색 |
| | LocalData | 로컬 파일 파싱 (CIF, POSCAR 등) |
| **Simulation** | MLIPRunner | MACE/CHGNet 등 MLIP MD 실행 |
| | DFTRunner | VASP, Quantum ESPRESSO DFT 계산 |
| | Structure | 초셀 생성, 결함 도입, 도핑 |
| **ML** | Dataset | 데이터셋 구축 (특성 추출, 분할) |
| | Training | PyTorch + PyG 모델 학습 |
| | HPO | Optuna 하이퍼파라미터 최적화 |
| | Evaluation | Matbench Discovery 벤치마크 |
| | ActiveLearning | DFT ↔ ML 능동 학습 |
| | Generative | 생성 모델 (역설계) |
| **Analysis** | Property | RDF, MSD 등 물성 분석 |
| | Validator | 물리 법칙 기반 규칙 검증 |
| **Output** | Report | 연구 보고서 자동 생성 |

### 4.3 Inter-Agent 통신 (`core/message.py`)

Agent 간 모든 통신은 `AgentMessage`를 통해 이루어진다.

```
AgentMessage
├── sender: str          # 보내는 Agent 이름
├── receiver: str        # 받는 Agent 이름
├── action: str          # 요청 행동 ("run_md", "evaluate_model")
├── payload: dict        # 행동 파라미터
├── id: str (auto)       # UUID
├── timestamp: datetime  # 생성 시각
├── status: MessageStatus
│   └── PENDING → IN_PROGRESS → COMPLETED / FAILED / NEEDS_HUMAN
├── result: Any          # 실행 결과
├── artifacts: list[str] # 생성된 파일 경로
├── error: str | None
├── parent_id: str | None      # 응답 대상 메시지 ID
└── research_card_id: str | None
```

**메시지 흐름 예시:**

```
연구자: "Si의 열전도율을 MACE로 계산해줘"
    │
    ▼
[PM Agent] → Research Card 생성, PDCA Plan 단계 시작
    │
    ▼
[Planner Agent] → DAG 생성:
    Structure(Si bulk) → MLIPRunner(MACE, NVT) → Property(thermal_conductivity)
    │
    ▼
[Router Agent] → 각 DAG 노드를 해당 Agent에 배정
    │
    ├──► [Structure Agent] → Si bulk 구조 생성 (pymatgen)
    │       │ artifacts: ["si_bulk.cif"]
    │       ▼
    ├──► [MLIP Runner Agent] → MACE MD 실행 (ASE)
    │       │ artifacts: ["md_trajectory.traj"]
    │       ▼
    └──► [Property Agent] → 열전도율 계산 (Green-Kubo)
            │ result: {"thermal_conductivity": 148.5, "unit": "W/mK"}
            ▼
[PM Agent] → Check 단계: Validator로 결과 검증
    │
    ▼
[Validator Agent] → 문헌 값(150 W/mK)과 비교, 1% 오차 → PASS
    │
    ▼
[PM Agent] → Act 단계: 보고서 생성 지시
    │
    ▼
[Report Agent] → 최종 보고서 생성
```

### 4.4 Tool 시스템 (`core/tools.py`)

`@tool` 데코레이터로 Agent가 사용할 도구를 등록한다.

```python
@tool(
    name="run_mace_md",
    description="MACE 모델로 MD 시뮬레이션 실행",
    params={"structure": "ASE Atoms 객체", "temperature": "K 단위 온도"}
)
def run_mace_md(structure: Atoms, temperature: float) -> dict:
    ...
```

- `ToolRegistry`: Agent별 도구 목록 관리
- LLM의 tool use 기능과 연동하여 Agent가 자율적으로 도구 호출
- 각 Agent는 `_register_tools()`에서 자기 도구만 등록

### 4.5 LLM Provider (`core/llm_provider.py`)

```
LLMProviderFactory.create(config)
├── AnthropicProvider (Claude) ← primary
├── OpenAIProvider (GPT)       ← fallback
└── OllamaProvider (local)     ← offline
```

- Fallback 체인: Config에 `fallback` LLMConfig를 지정하면 자동 전환
- Tool use 추상화: 각 provider의 function calling을 통일된 인터페이스로 감싼다
- 비용 추적: 호출당 토큰 수/비용을 Session Memory에 기록

---

## 5. 데이터 흐름

### 5.1 초기화 (`matsci-builder init`)

```
[사용자] ──► [init_wizard.py]
                  │
                  ├── EnvironmentDetector.detect_all()
                  │     └── 각 도구 설치 여부 확인 (subprocess)
                  │
                  ├── suggest_agents(results) → AgentsConfig
                  │
                  ├── 대화형 위자드 (LLM 키, 데이터소스 등)
                  │
                  └── ConfigLoader.save() → matsci-builder.yaml
```

### 5.2 세션 실행 (`matsci-builder run`)

```
[세션 시작]
    │
    ├── 1. Config 로드 + 검증
    ├── 2. LLM Provider 생성
    ├── 3. Memory 복원 (이전 세션 데이터)
    ├── 4. AgentRegistry.build_all()
    └── 5. 활성 Research Card 로드
         │
         ▼
[대화 루프]
    │
    ├── 사용자 입력
    ├── PM Agent → PDCA 단계 판단
    ├── Planner → DAG 생성
    ├── Router → Agent 배정 + 실행
    ├── 결과 → Memory 저장
    └── 반복...
         │
         ▼
[세션 종료]
    │
    ├── 1. Working Memory → Session Memory flush
    ├── 2. Research Card 상태 저장
    ├── 3. Config 변경사항 저장
    └── 4. Vector Store persist
```

---

## 6. 확장성 설계

### 6.1 새 Agent 추가

1. `agents/<category>/new_agent.py`에서 `BaseAgent` 상속
2. `_register_tools()`, `execute()` 구현
3. `core/registry.py`의 `AGENT_CLASS_MAP`에 등록
4. `config/detector.py`에 감지 로직 추가 (해당 도구가 있는 경우)

### 6.2 Builder Agent의 동적 Agent 생성

런타임에 기존 Agent의 조합으로 새 Agent를 동적 생성할 수 있다:

```python
# Builder Agent가 LLM에 요청하여 새 Agent 코드 생성
# → 메모리에 등록 → Router가 배정 가능하게 됨
registry.register("custom_phonon_agent", new_agent)
```

### 6.3 Knowledge Base 확장

`knowledge/` 디렉토리에 YAML 파일을 추가하면 Agent가 참조할 수 있다:
- `mlip_models.yaml`: MLIP 모델 DB (벤치마크, 적합 용도)
- `validation_rules.yaml`: 물리 검증 규칙
- `element_properties.yaml`: 원소별 물성 데이터
- `benchmarks.yaml`: Matbench Discovery 데이터

---

## 7. 구현 순서 (Critical Path)

Phase별 의존 관계를 고려한 구현 순서:

### Phase 1: Foundation (16개 모듈)

```
schema.py → loader.py → detector.py → base_agent.py → llm_provider.py
→ tools.py → message.py → registry.py → store.py → working.py
→ session_mem.py → longterm.py → research_card.py → session.py
→ main.py → init_wizard.py
```

### Phase 2: Core Agents (7개 모듈)

```
planner.py → router.py → builder.py → cycle.py → hypothesis.py
→ decision.py → pm_agent.py
```

### Phase 3: Domain Agents (9개 모듈)

```
literature.py, data_scout.py, structure.py, mlip_runner.py,
property.py, validator.py, dataset.py, training.py, evaluation.py
```

### Phase 4: Advanced + Polish (8개 모듈)

```
hpo.py, active_learn.py, generative.py, dft_runner.py,
report.py, Knowledge Base YAML, 테스트 코드
```

---

## 8. 디렉토리 구조

```
matsci-agent-builder/
├── CLAUDE.md                        # Claude Code 지시서
├── pyproject.toml                   # 패키지 설정
├── README.md
├── matsci-builder.yaml              # 생성된 설정 파일 (gitignore)
│
├── src/matsci_builder/
│   ├── __init__.py
│   ├── cli/                         # CLI 인터페이스
│   │   ├── main.py                  # typer app (matsci-builder 명령)
│   │   └── init_wizard.py           # 대화형 초기화 위자드
│   │
│   ├── config/                      # 설정 관리
│   │   ├── schema.py                # Pydantic v2 스키마
│   │   ├── loader.py                # YAML 로드/저장/검증
│   │   └── detector.py              # 환경 자동 감지
│   │
│   ├── core/                        # 핵심 인프라
│   │   ├── base_agent.py            # BaseAgent 추상 클래스
│   │   ├── llm_provider.py          # LLM 추상화 (Anthropic/OpenAI/Ollama)
│   │   ├── registry.py              # AgentRegistry + DI
│   │   ├── message.py               # AgentMessage 프로토콜
│   │   ├── session.py               # SessionManager
│   │   └── tools.py                 # @tool 데코레이터 + ToolRegistry
│   │
│   ├── memory/                      # 3-tier 메모리
│   │   ├── store.py                 # MemoryStore 인터페이스
│   │   ├── working.py               # Working Memory (RAM)
│   │   ├── session_mem.py           # Session Memory (SQLite)
│   │   ├── longterm.py              # Long-term Memory (ChromaDB)
│   │   └── research_card.py         # Research Card CRUD
│   │
│   ├── agents/                      # Agent 구현
│   │   ├── core/                    # Core Agents (항상 활성)
│   │   │   ├── pm_agent.py
│   │   │   ├── planner.py
│   │   │   ├── router.py
│   │   │   └── builder.py
│   │   ├── data/                    # 데이터 수집
│   │   │   ├── literature.py
│   │   │   ├── data_scout.py
│   │   │   └── local_data.py
│   │   ├── simulation/              # 시뮬레이션
│   │   │   ├── mlip_runner.py
│   │   │   ├── dft_runner.py
│   │   │   └── structure.py
│   │   ├── ml/                      # ML 연구
│   │   │   ├── dataset.py
│   │   │   ├── training.py
│   │   │   ├── hpo.py
│   │   │   ├── evaluation.py
│   │   │   ├── active_learn.py
│   │   │   └── generative.py
│   │   ├── analysis/                # 분석
│   │   │   ├── property.py
│   │   │   └── validator.py
│   │   └── output/                  # 출력
│   │       └── report.py
│   │
│   ├── knowledge/                   # Knowledge Base (YAML)
│   │   ├── mlip_models.yaml
│   │   ├── validation_rules.yaml
│   │   ├── element_properties.yaml
│   │   └── benchmarks.yaml
│   │
│   └── pdca/                        # PDCA 사이클 엔진
│       ├── cycle.py
│       ├── hypothesis.py
│       └── decision.py
│
├── tests/                           # 테스트
│   ├── test_config/
│   ├── test_core/
│   ├── test_memory/
│   ├── test_agents/
│   └── test_pdca/
│
└── docs/design/                     # 설계 문서
    ├── architecture.md              # ← 이 문서
    ├── memory-architecture.md
    ├── pdca-cycle.md
    ├── ml-agents.md
    └── session-lifecycle.md
```
