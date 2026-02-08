# 🏭 MatSci Research Agent Builder

재료과학 연구자가 자연어로 질문하면, 자동으로 에이전트를 조합하여 연구 파이프라인을 실행하는 Multi-Agent 시스템.

## Claude Code로 구현하기

### 1. 사전 준비

```bash
# Claude Code 설치 (Node.js 18+ 필요)
npm install -g @anthropic-ai/claude-code

# 프로젝트 디렉토리로 이동
cd matsci-agent-builder

# Python 가상환경
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Claude Code 시작

```bash
# 프로젝트 루트에서 실행 — CLAUDE.md를 자동으로 읽음
claude
```

Claude Code는 프로젝트 루트의 `CLAUDE.md`를 자동으로 읽고, 전체 아키텍처와 구현 순서를 이해합니다.

### 3. 단계별 구현 프롬프트

아래 프롬프트를 순서대로 Claude Code에 입력하세요.

---

#### Phase 1: Foundation

```
Phase 1 시작. CLAUDE.md의 구현 순서 Phase 1을 따라서,
config/schema.py부터 구현해줘.

1. config/schema.py — Pydantic v2 스키마 (CLAUDE.md의 설정 스키마 섹션 참고)
2. config/loader.py — YAML 로드/저장/검증
3. config/detector.py — 환경 자동 감지

각 파일마다 대응하는 테스트도 tests/에 만들어줘.
```

```
계속해서 core 모듈 구현:
4. core/base_agent.py — BaseAgent 추상 클래스
5. core/llm_provider.py — Anthropic/OpenAI/Ollama 통합
6. core/tools.py — @tool 데코레이터 + ToolRegistry
7. core/message.py — AgentMessage 프로토콜

CLAUDE.md의 각 섹션 설계를 따라서 구현해줘.
```

```
Memory 모듈 구현:
8. memory/store.py — MemoryStore 인터페이스
9. memory/working.py — Working Memory (dict 기반)
10. memory/session_mem.py — Session Memory (aiosqlite)
11. memory/longterm.py — Long-term Memory (ChromaDB)
12. memory/research_card.py — Research Card + SQLite 테이블

CLAUDE.md의 Memory Architecture 섹션과 SQL 스키마를 참고해줘.
```

```
Session과 CLI 구현:
13. core/registry.py — AgentRegistry + AGENT_CLASS_MAP
14. core/session.py — SessionManager (startup/shutdown)
15. cli/main.py — typer 기반 CLI
16. cli/init_wizard.py — matsci-builder init 대화형 위자드

이제 `matsci-builder init`를 실행하면 환경을 감지하고 YAML을 생성할 수 있어야 해.
```

#### Phase 2: Core Agents

```
Phase 2 시작. Core Agent 구현:
17. agents/core/planner.py — 자연어 → DAG (NetworkX)
18. agents/core/router.py — 태스크 → Agent 배정 (Registry 참조)
19. agents/core/builder.py — 동적 Agent 생성

Planner는 LLM에게 JSON 형식의 DAG를 생성하도록 프롬프트하고,
Router는 Registry에 등록된 Agent 목록을 보고 가장 적합한 Agent를 선택해.
```

```
PDCA 엔진 + PM Agent:
20. pdca/cycle.py — PDCACycleEngine 상태 머신
21. pdca/hypothesis.py — Hypothesis 라이프사이클
22. pdca/decision.py — 의사결정 트리
23. agents/core/pm_agent.py — Research PM Agent

CLAUDE.md의 PDCA 섹션을 충실히 따라서.
PM Agent는 Research Card를 관리하고, PDCA 사이클을 자동으로 진행해.
```

#### Phase 3: Domain Agents

```
Data + Simulation Agent:
24. agents/data/literature.py — arXiv + Semantic Scholar API
25. agents/data/data_scout.py — Materials Project API
26. agents/simulation/structure.py — pymatgen 기반 구조 빌더
27. agents/simulation/mlip_runner.py — ASE + MACE/CHGNet MD 실행
28. agents/analysis/property.py — RDF, MSD, 확산계수
29. agents/analysis/validator.py — 물리 검증 규칙

Knowledge Base도 같이 만들어줘:
- knowledge/mlip_models.yaml
- knowledge/validation_rules.yaml
```

```
ML Research Agent:
30. agents/ml/dataset.py — 오픈DB 수집 + PyG 변환
31. agents/ml/training.py — PyTorch+PyG 학습 자동화
32. agents/ml/evaluation.py — 메트릭 + Matbench

training.py는 분산학습(DDP), 체크포인트, 과적합 감지를 포함해야 해.
evaluation.py는 MAE/RMSE/R² + parity plot + ablation 지원.
```

#### Phase 4: Advanced

```
나머지 Agent + 통합:
33. agents/ml/hpo.py — Optuna 기반
34. agents/ml/active_learn.py — DFT↔ML 루프
35. agents/output/report.py — Markdown 보고서 자동 생성

마지막으로 E2E 통합 테스트를 만들어줘:
- tests/test_e2e/test_li3ps4_workflow.py
  "Li3PS4의 Li 확산계수를 계산해줘" → 전체 파이프라인 테스트
```

---

### 4. 유용한 Claude Code 명령

```bash
# 특정 파일 구현 요청
claude "config/schema.py를 CLAUDE.md 스펙대로 구현해줘"

# 테스트 실행 후 수정 요청
claude "pytest tests/test_config/ 실행하고 실패하는 테스트 수정해줘"

# 전체 구조 점검
claude "현재 구현 상태를 점검하고, CLAUDE.md의 구현 순서 대비 빠진 부분을 알려줘"

# 리팩토링
claude "core/registry.py가 200줄이 넘었어. CLAUDE.md 규칙대로 분리해줘"
```

### 5. 진행 상황 추적

Claude Code에게 주기적으로:
```
현재까지 구현된 파일 목록과 CLAUDE.md Phase 대비 진행률을 알려줘.
TODO나 미구현 부분이 있으면 리스트업해줘.
```

## 아키텍처 참고

- `CLAUDE.md` — 전체 아키텍처 + 구현 지시서
- `docs/design/` — 상세 설계 문서
- Notion: https://www.notion.so/300e5004b03e815c982ceb604cc0904e
