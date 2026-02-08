# MatSci Research Agent Builder

## 프로젝트 개요

재료과학 연구자가 자연어로 질문하면, 자동으로 에이전트를 조합하여 **문헌조사 → 모델선택 → 구조준비 → 시뮬레이션 → 분석 → 검증 → 보고서** 파이프라인을 실행하는 Multi-Agent 시스템.

핵심 차별점: `matsci-builder init` CLI가 연구자의 환경(설치된 MLIP, DFT, ML 프레임워크, 데이터소스)을 자동 감지하고, 그에 맞는 Agent만 선택적으로 빌드한다.

## 기술 스택

- **Language**: Python 3.10+
- **LLM**: Anthropic Claude API (primary), OpenAI (fallback), Ollama (local)
- **Structure**: pymatgen
- **Simulation**: ASE, LAMMPS (optional)
- **MLIP**: MACE, CHGNet, SevenNet, M3GNet, MatterSim, ORB
- **ML Training**: PyTorch + PyG (torch_geometric)
- **HPO**: Optuna
- **Vector Store**: ChromaDB
- **Config**: Pydantic + PyYAML
- **DB**: SQLite (Research Cards, Session)
- **DAG**: NetworkX
- **Viz**: matplotlib, plotly
- **CLI**: typer + rich

## 프로젝트 구조

```
matsci-agent-builder/
├── CLAUDE.md                    # 이 파일 (Claude Code 지시서)
├── pyproject.toml               # 패키지 설정
├── README.md
│
├── src/
│   └── matsci_builder/
│       ├── __init__.py
│       ├── cli/                  # CLI 인터페이스
│       │   ├── __init__.py
│       │   ├── main.py           # typer app (matsci-builder 명령)
│       │   └── init_wizard.py    # matsci-builder init 대화형 위자드
│       │
│       ├── config/               # 설정 관리
│       │   ├── __init__.py
│       │   ├── schema.py         # Pydantic 스키마 (MatSciConfig)
│       │   ├── loader.py         # YAML 로드/저장/검증
│       │   └── detector.py       # 환경 자동 감지 (어떤 도구가 설치되었는지)
│       │
│       ├── core/                 # 핵심 인프라
│       │   ├── __init__.py
│       │   ├── base_agent.py     # BaseAgent 추상 클래스
│       │   ├── llm_provider.py   # LLM 추상화 (Anthropic/OpenAI/Ollama)
│       │   ├── registry.py       # AgentRegistry (Config → Agent 인스턴스화)
│       │   ├── message.py        # Inter-Agent 메시지 프로토콜
│       │   ├── session.py        # SessionManager (시작/종료 라이프사이클)
│       │   └── tools.py          # @tool 데코레이터 + ToolRegistry
│       │
│       ├── memory/               # 3-tier 메모리
│       │   ├── __init__.py
│       │   ├── store.py          # MemoryStore 인터페이스
│       │   ├── working.py        # Working Memory (세션 내 RAM)
│       │   ├── session_mem.py    # Session Memory (SQLite, 세션 간)
│       │   ├── longterm.py       # Long-term Memory (ChromaDB + SQLite)
│       │   └── research_card.py  # Research Card 데이터모델 + CRUD
│       │
│       ├── agents/               # Agent 구현
│       │   ├── __init__.py
│       │   ├── core/             # 항상 활성화되는 Core Agents
│       │   │   ├── pm_agent.py       # Research PM Agent (PDCA 사이클 관리)
│       │   │   ├── planner.py        # Planner (자연어 → DAG)
│       │   │   ├── router.py         # Router (태스크 → Agent 배정)
│       │   │   └── builder.py        # Builder (동적 Agent 생성)
│       │   │
│       │   ├── data/             # 데이터 Agent
│       │   │   ├── literature.py     # 논문 검색 (arXiv, Semantic Scholar)
│       │   │   ├── data_scout.py     # Materials Project, AFLOW 검색
│       │   │   └── local_data.py     # 로컬 파일 파싱
│       │   │
│       │   ├── simulation/       # 시뮬레이션 Agent
│       │   │   ├── mlip_runner.py    # MLIP MD 실행
│       │   │   ├── dft_runner.py     # DFT 계산 실행
│       │   │   └── structure.py      # 구조 빌더 (초셀, 결함, 도핑)
│       │   │
│       │   ├── ml/               # ML Research Agent
│       │   │   ├── dataset.py        # Dataset Builder
│       │   │   ├── training.py       # Training Agent (PyTorch+PyG)
│       │   │   ├── hpo.py            # HPO Agent (Optuna)
│       │   │   ├── evaluation.py     # Evaluation + Matbench
│       │   │   ├── active_learn.py   # Active Learning (DFT↔ML)
│       │   │   └── generative.py     # Generative Model Agent
│       │   │
│       │   ├── analysis/         # 분석 Agent
│       │   │   ├── property.py       # 물성 분석 (RDF, MSD 등)
│       │   │   └── validator.py      # 물리 검증 (규칙 기반)
│       │   │
│       │   └── output/           # 출력 Agent
│       │       └── report.py         # 보고서 생성
│       │
│       ├── knowledge/            # Knowledge Base (YAML)
│       │   ├── mlip_models.yaml      # MLIP 모델 DB (6개 모델 사양)
│       │   ├── validation_rules.yaml # 물리 검증 규칙
│       │   ├── element_properties.yaml
│       │   └── benchmarks.yaml       # Matbench Discovery 데이터
│       │
│       └── pdca/                 # PDCA 사이클 엔진
│           ├── __init__.py
│           ├── cycle.py              # PDCA 상태 머신
│           ├── hypothesis.py         # 가설 라이프사이클 관리
│           └── decision.py           # 의사결정 트리 (자동/수동)
│
├── tests/
│   ├── test_config/
│   ├── test_core/
│   ├── test_memory/
│   ├── test_agents/
│   └── test_pdca/
│
└── docs/
    └── design/                   # 설계 문서 (참고용)
        ├── architecture.md
        ├── pdca-cycle.md
        ├── ml-agents.md
        ├── memory-architecture.md
        └── session-lifecycle.md
```

## 구현 순서 (CRITICAL PATH)

**반드시 이 순서대로 구현할 것. 앞 단계가 뒷 단계의 의존성.**

### Phase 1: Foundation (먼저!)

1. `config/schema.py` — Pydantic 스키마 (아래 '설정 스키마' 섹션 참고)
2. `config/loader.py` — YAML 로드/저장/검증
3. `config/detector.py` — 환경 자동 감지
4. `core/base_agent.py` — BaseAgent 추상 클래스
5. `core/llm_provider.py` — LLM 추상화 계층
6. `core/tools.py` — @tool 데코레이터
7. `core/message.py` — AgentMessage 프로토콜
8. `core/registry.py` — AgentRegistry + DI
9. `memory/store.py` — MemoryStore 인터페이스
10. `memory/working.py` — Working Memory
11. `memory/session_mem.py` — Session Memory (SQLite)
12. `memory/longterm.py` — Long-term Memory (ChromaDB)
13. `memory/research_card.py` — Research Card 데이터모델
14. `core/session.py` — SessionManager
15. `cli/main.py` — 기본 CLI 뼈대
16. `cli/init_wizard.py` — matsci-builder init

### Phase 2: Core Agents

17. `agents/core/planner.py` — 자연어 → DAG
18. `agents/core/router.py` — 태스크 → Agent 배정
19. `agents/core/builder.py` — 동적 Agent 생성
20. `pdca/cycle.py` — PDCA 상태 머신
21. `pdca/hypothesis.py` — 가설 라이프사이클
22. `pdca/decision.py` — 의사결정 트리
23. `agents/core/pm_agent.py` — Research PM Agent

### Phase 3: Domain Agents

24. `agents/data/literature.py`
25. `agents/data/data_scout.py`
26. `agents/simulation/structure.py`
27. `agents/simulation/mlip_runner.py`
28. `agents/analysis/property.py`
29. `agents/analysis/validator.py`
30. `agents/ml/dataset.py`
31. `agents/ml/training.py`
32. `agents/ml/evaluation.py`

### Phase 4: Advanced + Polish

33. `agents/ml/hpo.py`
34. `agents/ml/active_learn.py`
35. `agents/ml/generative.py`
36. `agents/simulation/dft_runner.py`
37. `agents/output/report.py`
38. Knowledge Base YAML 파일들
39. 테스트 코드

## 핵심 설계 상세

---

### 설정 스키마 (config/schema.py)

Pydantic v2 BaseModel로 정의. `matsci-builder init`이 이 스키마에 맞는 YAML을 생성하고, 매 세션마다 이걸 로드해서 Agent를 빌드한다.

```python
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class LLMProvider(str, Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OLLAMA = "ollama"

class LLMConfig(BaseModel):
    provider: LLMProvider = LLMProvider.ANTHROPIC
    model: str = "claude-sonnet-4-20250514"
    api_key_env: str = "ANTHROPIC_API_KEY"  # 환경변수 이름 (키 자체는 저장 안함!)
    fallback: Optional["LLMConfig"] = None

class MLIPModelConfig(BaseModel):
    available: bool = False
    version: Optional[str] = None
    models: list[str] = []  # 사용 가능한 체크포인트 목록
    gpu: bool = False

class SimulationConfig(BaseModel):
    mlip: dict[str, MLIPModelConfig] = {}  # "mace", "chgnet", "severnet" 등
    dft: dict[str, "DFTConfig"] = {}       # "vasp", "qe" 등
    md: dict[str, "ToolConfig"] = {}       # "ase", "lammps" 등

class MLConfig(BaseModel):
    pytorch: Optional["ToolConfig"] = None
    pyg: Optional["ToolConfig"] = None
    cuda: Optional[str] = None
    gpus: int = 0
    optuna: Optional["ToolConfig"] = None
    wandb: Optional["WandBConfig"] = None
    matbench: Optional["ToolConfig"] = None

class MemoryConfig(BaseModel):
    vector_store: "VectorStoreConfig"
    research_cards: "ResearchCardConfig"
    lessons_learned_path: str = "./.matsci-builder/lessons.yaml"
    session_history_path: str = "./.matsci-builder/sessions/"

class PDCAConfig(BaseModel):
    auto_mode: bool = False          # True면 사람 확인 없이 자동
    max_iterations: int = 10
    human_checkpoints: list[str] = ["act.decision", "plan.hypothesis"]

class AgentsConfig(BaseModel):
    """활성화할 Agent 목록. Config에 있는 Agent만 빌드된다."""
    core: list[str] = ["pm", "planner", "router", "memory", "builder"]
    data: list[str] = []
    simulation: list[str] = []
    ml: list[str] = []
    analysis: list[str] = []
    experiment: list[str] = []
    output: list[str] = ["report_writer", "chat"]

class MatSciConfig(BaseModel):
    """최상위 설정. matsci-builder.yaml의 루트."""
    project_name: str
    version: str = "0.3.0"
    llm: LLMConfig
    data: "DataConfig"
    simulation: SimulationConfig
    ml: MLConfig
    memory: MemoryConfig
    pdca: PDCAConfig
    agents: AgentsConfig
```

---

### BaseAgent (core/base_agent.py)

모든 Agent의 부모 클래스. LLM 호출, 도구 사용, 메시지 송수신을 표준화한다.

```python
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    """모든 Agent의 기본 클래스"""
    
    name: str                    # "mlip_runner", "pm" 등
    description: str             # Router가 참고하는 설명
    category: str                # "core", "simulation", "ml" 등
    
    def __init__(self, llm: LLMProvider, config: MatSciConfig, 
                 memory: MemoryStore, **kwargs):
        self.llm = llm
        self.config = config
        self.memory = memory
        self.tools = ToolRegistry()
        self._register_tools()    # 각 Agent가 자기 도구 등록
    
    @abstractmethod
    def _register_tools(self):
        """Agent별 도구 등록"""
        pass
    
    @abstractmethod
    async def execute(self, message: AgentMessage) -> AgentMessage:
        """메시지를 받아 처리하고 결과 메시지를 반환"""
        pass
    
    async def call_llm(self, prompt: str, tools: list = None) -> str:
        """LLM 호출 (도구 사용 포함)"""
        pass
    
    def get_capabilities(self) -> dict:
        """Router가 참고할 Agent 역량 정보 반환"""
        return {
            "name": self.name,
            "description": self.description,
            "tools": [t.name for t in self.tools.list()],
        }
```

---

### AgentRegistry (core/registry.py)

Config를 읽어 해당하는 Agent만 인스턴스화한다. 런타임에 Builder Agent가 새 Agent를 추가할 수도 있다.

```python
# Agent 이름 → 클래스 매핑
AGENT_CLASS_MAP: dict[str, type[BaseAgent]] = {
    # Core (항상)
    "pm": ResearchPMAgent,
    "planner": PlannerAgent,
    "router": RouterAgent,
    "builder": BuilderAgent,
    # Data
    "literature": LiteratureAgent,
    "data_scout": DataScoutAgent,
    "local_data": LocalDataAgent,
    # Simulation
    "mlip_runner": MLIPRunnerAgent,
    "dft_runner": DFTRunnerAgent,
    "structure_builder": StructureBuilderAgent,
    # ML
    "dataset_builder": DatasetBuilderAgent,
    "training": TrainingAgent,
    "hpo": HPOAgent,
    "evaluation": EvaluationAgent,
    "active_learning": ActiveLearningAgent,
    "generative": GenerativeAgent,
    # Analysis
    "property_analyzer": PropertyAnalyzerAgent,
    "validator": ValidatorAgent,
    # Output
    "report_writer": ReportWriterAgent,
}

class AgentRegistry:
    def __init__(self, config: MatSciConfig):
        self.config = config
        self.agents: dict[str, BaseAgent] = {}
    
    def build_all(self, llm, memory) -> None:
        """Config의 agents 섹션에 있는 Agent만 생성"""
        for category in ["core", "data", "simulation", "ml", "analysis", "experiment", "output"]:
            agent_names = getattr(self.config.agents, category, [])
            for name in agent_names:
                if name in AGENT_CLASS_MAP:
                    cls = AGENT_CLASS_MAP[name]
                    self.agents[name] = cls(
                        llm=llm, config=self.config, memory=memory
                    )
    
    def get(self, name: str) -> BaseAgent:
        """Agent 조회. 없으면 KeyError."""
        return self.agents[name]
    
    def register(self, name: str, agent: BaseAgent) -> None:
        """런타임에 새 Agent 추가 (Builder Agent가 사용)"""
        self.agents[name] = agent
    
    def list_available(self) -> list[dict]:
        """Router가 참고할 전체 Agent 목록"""
        return [a.get_capabilities() for a in self.agents.values()]
```

---

### Inter-Agent Message Protocol (core/message.py)

Agent 간 모든 통신은 이 메시지를 통해 이루어진다.

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import uuid
from datetime import datetime

class MessageStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_HUMAN = "needs_human"

@dataclass
class AgentMessage:
    sender: str                    # Agent 이름 ("planner", "mlip_runner")
    receiver: str                  # 목적지 Agent 이름
    action: str                    # 요청 행동 ("run_md", "evaluate_model")
    payload: dict[str, Any]        # 행동에 필요한 파라미터
    
    # 자동 생성
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    status: MessageStatus = MessageStatus.PENDING
    
    # 결과 (실행 후 채워짐)
    result: Any = None
    artifacts: list[str] = field(default_factory=list)  # 생성된 파일 경로
    error: str | None = None
    
    # 추적
    parent_id: str | None = None   # 어떤 메시지에 대한 응답인지
    research_card_id: str | None = None  # 관련 Research Card
```

---

### SessionManager (core/session.py)

세션 시작/종료 시 상태를 관리한다. 이것이 "세션을 기억하는" 핵심 메커니즘.

```python
class SessionManager:
    """세션 라이프사이클 관리"""
    
    async def startup(self, config_path: str = "matsci-builder.yaml"):
        """세션 시작: Config 로드 → Memory 복원 → Agent 빌드"""
        # 1. Config 로드 + 검증
        self.config = ConfigLoader.load(config_path)
        
        # 2. LLM Provider 생성
        self.llm = LLMProviderFactory.create(self.config.llm)
        
        # 3. Memory 복원
        self.memory = MemoryManager(self.config.memory)
        await self.memory.restore()  # 이전 세션 데이터 로드
        
        # 4. Agent Registry 빌드
        self.registry = AgentRegistry(self.config)
        self.registry.build_all(self.llm, self.memory)
        
        # 5. 활성 Research Card 로드
        active_cards = await self.memory.research_cards.get_active()
        if active_cards:
            pm = self.registry.get("pm")
            pm.restore_cards(active_cards)
        
        return self
    
    async def shutdown(self):
        """세션 종료: 메모리 flush → Config 업데이트"""
        # 1. Working Memory → Session Memory로 flush
        await self.memory.flush()
        
        # 2. Research Card 상태 저장
        pm = self.registry.get("pm")
        await self.memory.research_cards.save_all(pm.active_cards)
        
        # 3. Config 변경사항 저장 (Builder가 추가한 Agent 등)
        ConfigLoader.save(self.config, self.config_path)
        
        # 4. Vector Store persist
        await self.memory.longterm.persist()
```

---

### Memory Architecture (memory/)

3-tier 메모리로 세션 간 연속성을 보장한다.

```python
# memory/store.py — 인터페이스
class MemoryStore(ABC):
    @abstractmethod
    async def store(self, key: str, value: Any, metadata: dict = None): ...
    @abstractmethod
    async def retrieve(self, key: str) -> Any: ...
    @abstractmethod
    async def search(self, query: str, top_k: int = 5) -> list: ...

# memory/research_card.py — PDCA 상태 추적의 핵심
@dataclass
class ResearchCard:
    id: str
    title: str
    main_question: str
    status: str  # "active", "completed", "paused"
    
    # PDCA 상태
    current_phase: str  # "plan", "do", "check", "act"
    current_sub_phase: str  # "P1", "P2", "D1" 등
    cycle_number: int = 1
    
    # 가설 추적
    hypotheses: list[Hypothesis] = field(default_factory=list)
    
    # 이력
    cycles: list[PDCACycle] = field(default_factory=list)
    lessons_learned: list[str] = field(default_factory=list)
    
    # 메타
    created_at: datetime
    updated_at: datetime
    total_compute_cost: float = 0.0  # GPU-hours
```

SQLite 테이블:
```sql
CREATE TABLE research_cards (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    main_question TEXT,
    status TEXT DEFAULT 'active',
    current_phase TEXT,
    current_sub_phase TEXT,
    cycle_number INTEGER DEFAULT 1,
    data JSON,  -- 전체 Research Card를 JSON으로 직렬화
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE hypotheses (
    id TEXT PRIMARY KEY,
    card_id TEXT REFERENCES research_cards(id),
    statement TEXT,
    status TEXT,  -- proposed/testing/confirmed/partial/rejected/archived
    evidence_for JSON,
    evidence_against JSON,
    success_criteria JSON,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE pdca_cycles (
    id TEXT PRIMARY KEY,
    card_id TEXT REFERENCES research_cards(id),
    cycle_number INTEGER,
    phase_data JSON,  -- plan/do/check/act 각 단계 결과
    compute_cost REAL,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE session_summaries (
    id TEXT PRIMARY KEY,
    session_start TIMESTAMP,
    session_end TIMESTAMP,
    summary TEXT,
    active_card_ids JSON,
    key_decisions JSON
);
```

---

### PDCA Cycle Engine (pdca/)

Research PM Agent가 사용하는 PDCA 상태 머신.

```python
# pdca/cycle.py
class PDCAPhase(str, Enum):
    PLAN = "plan"
    DO = "do"
    CHECK = "check"
    ACT = "act"

class PDCASubPhase(str, Enum):
    # Plan
    P1_DECOMPOSE = "P1"      # 연구 질문 분해
    P2_HYPOTHESIZE = "P2"    # 가설 수립
    P3_DESIGN = "P3"         # 실험 설계 (DAG)
    P4_CRITERIA = "P4"       # 성공 기준 정의
    # Do
    D1_SETUP = "D1"          # 환경 준비
    D2_EXECUTE = "D2"        # DAG 실행
    D3_MONITOR = "D3"        # 모니터링
    D4_COLLECT = "D4"        # 데이터 수집
    # Check
    C1_VALIDATE = "C1"       # 물리 검증
    C2_TEST = "C2"           # 가설 판정
    C3_COMPARE = "C3"        # 문헌 비교
    C4_CONVERGENCE = "C4"    # 수렴성 평가
    # Act
    A1_INTERPRET = "A1"      # 결과 해석
    A2_DECIDE = "A2"         # 방향 결정
    A3_ADJUST = "A3"         # 파라미터 조정
    A4_LEARN = "A4"          # 교훈 저장

class HypothesisStatus(str, Enum):
    PROPOSED = "proposed"
    TESTING = "testing"
    CONFIRMED = "confirmed"
    PARTIAL = "partial"
    REJECTED = "rejected"
    REVISED = "revised"
    ARCHIVED = "archived"

class PDCACycleEngine:
    """PDCA 사이클 상태 머신"""
    
    TRANSITIONS = {
        "P1": "P2", "P2": "P3", "P3": "P4", "P4": "D1",
        "D1": "D2", "D2": "D3", "D3": "D4", "D4": "C1",
        "C1": "C2", "C2": "C3", "C3": "C4", "C4": "A1",
        "A1": "A2", "A2": "A3", "A3": "A4", "A4": "P1",  # 다음 사이클
    }
    
    def advance(self, card: ResearchCard) -> PDCASubPhase:
        """다음 서브페이즈로 전진"""
        next_sub = self.TRANSITIONS[card.current_sub_phase]
        if next_sub == "P1":
            card.cycle_number += 1  # 새 사이클
        card.current_sub_phase = next_sub
        card.current_phase = self._sub_to_phase(next_sub)
        return next_sub
    
    def needs_human(self, sub_phase: str, config: PDCAConfig) -> bool:
        """이 시점에서 사람 확인이 필요한가?"""
        phase = self._sub_to_phase(sub_phase)
        checkpoint = f"{phase}.{self._sub_to_action(sub_phase)}"
        return checkpoint in config.human_checkpoints
```

---

### 환경 감지 (config/detector.py)

`matsci-builder init`의 핵심. 설치된 도구를 자동으로 발견한다.

```python
class EnvironmentDetector:
    """시스템에 설치된 도구를 자동 감지"""
    
    CHECKS = {
        # Simulation
        "mace": "python -c 'import mace; print(mace.__version__)'",
        "chgnet": "python -c 'import chgnet; print(chgnet.__version__)'",
        "severnet": "python -c 'import sevenet; print(sevenet.__version__)'",
        "ase": "python -c 'import ase; print(ase.__version__)'",
        "vasp": "which vasp_std",
        "lammps": "python -c 'import lammps'",
        # ML
        "pytorch": "python -c 'import torch; print(torch.__version__)'",
        "pyg": "python -c 'import torch_geometric; print(torch_geometric.__version__)'",
        "cuda": "python -c 'import torch; print(torch.version.cuda) if torch.cuda.is_available() else exit(1)'",
        "optuna": "python -c 'import optuna; print(optuna.__version__)'",
        "wandb": "python -c 'import wandb; print(wandb.__version__)'",
        "matbench": "python -c 'from matbench.bench import MatbenchBenchmark'",
        # Data
        "mp_api": "python -c 'from mp_api.client import MPRester'",
    }
    
    async def detect_all(self) -> dict[str, ToolDetectionResult]:
        """모든 도구 감지 결과 반환"""
        pass
    
    def suggest_agents(self, results: dict) -> AgentsConfig:
        """감지 결과에 따라 활성화할 Agent 목록 결정"""
        agents = AgentsConfig()
        
        if results["pytorch"].available:
            agents.ml = ["dataset_builder", "training", "evaluation"]
            if results["optuna"].available:
                agents.ml.append("hpo")
            if results.get("dft_runner") and results["pytorch"].available:
                agents.ml.append("active_learning")
        
        if any(results[m].available for m in ["mace", "chgnet", "severnet"]):
            agents.simulation = ["mlip_runner", "structure_builder"]
        
        if results.get("vasp", {}).get("available"):
            agents.simulation.append("dft_runner")
        
        return agents
```

---

### Knowledge Base 파일들 (knowledge/)

YAML 파일로 도메인 지식을 저장. Agent가 참조한다.

```yaml
# knowledge/mlip_models.yaml
models:
  mace-mp-0:
    name: "MACE-MP-0"
    type: "equivariant_message_passing"
    elements: "all (89 elements)"
    training_data: "MPtrj (150K structures)"
    energy_mae_mev: 11.8
    force_mae_mev_A: 37.6
    best_for: ["phonons", "diffusion", "complex oxides"]
    checkpoints: ["small", "medium", "large"]
    gpu_required: false
    python_package: "mace-torch"
    
  chgnet:
    name: "CHGNet"
    type: "graph_neural_network"
    elements: "all (89 elements)"
    energy_mae_mev: 22
    force_mae_mev_A: 51
    best_for: ["charge-dependent", "battery", "fast_screening"]
    gpu_required: false
    python_package: "chgnet"
```

## 코딩 규칙

1. **Type hints 필수** — 모든 함수에 parameter와 return type 명시
2. **Async 우선** — Agent 실행은 모두 async/await
3. **Pydantic v2** — 데이터 검증에 Pydantic v2 사용
4. **테스트** — 각 모듈에 대응하는 pytest 파일 작성
5. **에러 처리** — Agent 실패 시 graceful degradation (다른 Agent로 fallback)
6. **로깅** — `structlog` 사용, Agent별로 컨텍스트 포함
7. **docstring** — Google style, 한국어/영어 혼용 가능
8. **한 파일 300줄 이하** — 넘으면 분리

## 참고

- 이 프로젝트의 전체 아키텍처 설계는 `docs/design/` 디렉토리에 있음
- Notion 프로젝트 보드: https://www.notion.so/300e5004b03e815c982ceb604cc0904e
- Task 보드: https://www.notion.so/db460acdd4e544fd8444aafaf5418410
