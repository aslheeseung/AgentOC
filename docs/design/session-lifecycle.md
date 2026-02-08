# 세션 라이프사이클 설계

## 1. 개요

SessionManager는 `matsci-builder` 실행의 전체 라이프사이클을 관리한다. 세션 시작 시 이전 상태를 복원하고, 종료 시 현재 상태를 안전하게 저장한다. 이를 통해 연구자는 여러 세션에 걸쳐 연구를 이어갈 수 있다.

### 세션의 정의

**세션** = `matsci-builder run` 명령 실행부터 종료까지의 한 단위
- 하나의 세션에서 여러 Research Card를 동시에 작업할 수 있다
- 세션 간 상태는 Session Memory(SQLite)에 영구 저장된다
- 비정상 종료 시에도 복구 가능하도록 설계한다

---

## 2. 세션 라이프사이클 전체도

```
┌─────────────────────────────────────────────────────────┐
│                    SESSION LIFECYCLE                      │
│                                                          │
│  ┌──────────┐    ┌───────────┐    ┌───────────┐         │
│  │ STARTUP  │───►│   ACTIVE   │───►│ SHUTDOWN  │         │
│  │          │    │            │    │           │         │
│  │ 1.Config │    │ 대화 루프   │    │ 1.Flush   │         │
│  │ 2.LLM    │    │ Agent 실행 │    │ 2.Save    │         │
│  │ 3.Memory │    │ PDCA 진행  │    │ 3.Persist │         │
│  │ 4.Agents │    │            │    │           │         │
│  │ 5.Restore│    │            │    │           │         │
│  └──────────┘    └───────────┘    └───────────┘         │
│                                                          │
│  [비정상 종료] ──► [다음 세션 Startup에서 복구]            │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Startup 단계

### 3.1 흐름

```python
async def startup(self, config_path: str = "matsci-builder.yaml") -> "SessionManager":
    # 1. Config 로드 + 검증
    self.config = ConfigLoader.load(config_path)

    # 2. LLM Provider 생성
    self.llm = LLMProviderFactory.create(self.config.llm)

    # 3. Memory 복원
    self.memory = MemoryManager(self.config.memory)
    await self.memory.restore()

    # 4. Agent Registry 빌드
    self.registry = AgentRegistry(self.config)
    self.registry.build_all(self.llm, self.memory)

    # 5. 활성 Research Card 로드
    active_cards = await self.memory.research_cards.get_active()
    if active_cards:
        pm = self.registry.get("pm")
        pm.restore_cards(active_cards)

    return self
```

### 3.2 단계별 상세

#### Step 1: Config 로드

```
matsci-builder.yaml
    │
    ▼
ConfigLoader.load()
    ├── YAML 파싱 (PyYAML)
    ├── Pydantic 검증 (MatSciConfig)
    │   ├── 필수 필드 확인
    │   ├── 타입 검증
    │   └── 기본값 적용
    ├── 환경변수 확인 (API 키 등)
    │   └── config.llm.api_key_env → os.environ 확인
    └── 반환: MatSciConfig 인스턴스
```

**에러 처리:**
- YAML 파일 없음 → "matsci-builder init을 먼저 실행하세요" 안내
- Pydantic 검증 실패 → 어떤 필드가 잘못되었는지 상세 에러
- API 키 환경변수 없음 → 경고 + fallback LLM 시도

#### Step 2: LLM Provider 생성

```
LLMConfig
    │
    ▼
LLMProviderFactory.create()
    ├── provider == "anthropic"
    │   └── AnthropicProvider(model="claude-sonnet-4-20250514", api_key=...)
    ├── provider == "openai"
    │   └── OpenAIProvider(model="gpt-4o", api_key=...)
    └── provider == "ollama"
        └── OllamaProvider(model="llama3.1", base_url="localhost:11434")
```

**Fallback 체인:**
```
primary (Anthropic) ─[실패]─► fallback (OpenAI) ─[실패]─► 에러
```

#### Step 3: Memory 복원

```
MemoryManager(config.memory)
    │
    ├── WorkingMemory 초기화 (빈 상태)
    │
    ├── SessionMemory 연결
    │   ├── SQLite DB 연결
    │   ├── 테이블 존재 확인 (없으면 생성)
    │   └── 마지막 세션 요약 로드
    │
    └── LongTermMemory 로드
        ├── ChromaDB 연결
        └── 기존 Collection 복원
```

#### Step 4: Agent Registry 빌드

```
AgentRegistry(config)
    │
    └── build_all(llm, memory)
        │
        ├── config.agents.core = ["pm", "planner", "router", "builder"]
        │   ├── ResearchPMAgent(llm, config, memory)
        │   ├── PlannerAgent(llm, config, memory)
        │   ├── RouterAgent(llm, config, memory)
        │   └── BuilderAgent(llm, config, memory)
        │
        ├── config.agents.simulation = ["mlip_runner", "structure_builder"]
        │   ├── MLIPRunnerAgent(llm, config, memory)
        │   └── StructureBuilderAgent(llm, config, memory)
        │
        ├── config.agents.ml = ["dataset_builder", "training", "evaluation"]
        │   ├── DatasetBuilderAgent(llm, config, memory)
        │   ├── TrainingAgent(llm, config, memory)
        │   └── EvaluationAgent(llm, config, memory)
        │
        └── ... (config에 있는 Agent만 생성)
```

#### Step 5: 활성 Research Card 복원

```
SessionMemory.get_active_cards()
    │
    └── SELECT * FROM research_cards WHERE status = 'active'
        │
        ├── card_1: "BaTiO3 강유전 전이" (D2 단계, Cycle 2)
        └── card_2: "Si 열전도율 예측" (C1 단계, Cycle 1)
            │
            ▼
PM Agent.restore_cards([card_1, card_2])
    └── "이전 세션에서 2개의 연구가 진행 중입니다:
         1. BaTiO3 강유전 전이 (Do 단계 - DAG 실행 중)
         2. Si 열전도율 예측 (Check 단계 - 물리 검증 중)
         어떤 연구를 이어가시겠습니까?"
```

---

## 4. Active 단계 (대화 루프)

### 4.1 메인 루프

```python
async def run_loop(self):
    """대화 루프: 사용자 입력 → Agent 실행 → 결과 표시"""
    while True:
        # 1. 사용자 입력 받기
        user_input = await self.get_user_input()

        if user_input in ("exit", "quit", "/exit"):
            break

        # 2. PM Agent가 입력 해석
        pm = self.registry.get("pm")
        intent = await pm.interpret(user_input)

        # 3. Intent에 따라 처리
        match intent.type:
            case "new_research":
                result = await pm.handle_new_question(intent.question)
            case "continue_research":
                result = await pm.advance_phase(intent.card_id)
            case "query":
                result = await pm.handle_query(intent.query)
            case "command":
                result = await self.handle_command(intent.command)

        # 4. 결과 Working Memory에 저장
        await self.memory.working.store(
            key=f"turn_{self.turn_count}",
            value=result,
            metadata={"type": "agent_result"}
        )

        # 5. 결과 표시
        self.display(result)
        self.turn_count += 1
```

### 4.2 Agent 실행 흐름

```
[사용자 입력]
    │
    ▼
[PM Agent] → Intent 해석
    │
    ├── 새 연구 질문 → Research Card 생성 → P1 시작
    │
    ├── 기존 연구 이어가기 → 현재 SubPhase 실행
    │   │
    │   ├── Plan 단계 → Planner Agent (DAG 생성)
    │   ├── Do 단계 → Router → 각 Agent 실행
    │   ├── Check 단계 → Validator + Literature
    │   └── Act 단계 → DecisionEngine
    │
    ├── 일반 질문 → LLM 직접 응답
    │
    └── 명령어 → CLI 명령 처리
        ├── /status → 현재 Research Card 상태
        ├── /cards → 전체 Card 목록
        ├── /pause → 현재 연구 일시중지
        └── /config → 설정 확인/변경
```

### 4.3 Working Memory 관리

대화 루프 중 Working Memory는 다음을 추적한다:

| 키 패턴 | 내용 |
|---------|------|
| `turn_{n}` | 각 턴의 입력/출력 |
| `agent_result_{msg_id}` | Agent 실행 결과 |
| `current_dag_{card_id}` | 현재 실행 중인 DAG |
| `context_{agent_name}` | Agent별 컨텍스트 |
| `last_session_summary` | 이전 세션 요약 |

---

## 5. Shutdown 단계

### 5.1 흐름

```python
async def shutdown(self):
    """세션 종료: 상태 저장"""
    # 1. Working Memory → Session Memory flush
    await self.memory.flush()

    # 2. Research Card 상태 저장
    pm = self.registry.get("pm")
    await self.memory.research_cards.save_all(pm.active_cards)

    # 3. 세션 요약 생성 + 저장
    summary = await self._generate_session_summary()
    await self.memory.session.save_session_summary(summary)

    # 4. Config 변경사항 저장 (Builder가 추가한 Agent 등)
    ConfigLoader.save(self.config, self.config_path)

    # 5. Vector Store persist
    await self.memory.longterm.persist()

    # 6. DB 연결 종료
    await self.memory.session.close()
```

### 5.2 단계별 상세

#### Step 1: Memory Flush

```
Working Memory (RAM)
    │
    ├── Agent 실행 결과 → Session Memory (pdca_cycles)
    ├── 가설 업데이트 → Session Memory (hypotheses)
    ├── 중요 결과 → Long-term Memory (임베딩)
    └── 임시 데이터 → 폐기
```

#### Step 2: Research Card 저장

```python
# PM Agent의 활성 카드들을 모두 Session Memory에 저장
for card in pm.active_cards.values():
    card.updated_at = datetime.now()
    await self.memory.research_cards.save_card(card)
```

#### Step 3: 세션 요약 생성

```python
async def _generate_session_summary(self) -> SessionSummary:
    """LLM을 사용하여 세션 요약 생성"""
    # Working Memory의 모든 턴을 LLM에 전달
    turns = await self.memory.working.list_keys(prefix="turn_")
    prompt = f"""
    이번 세션에서 수행한 작업을 요약해주세요:
    - 어떤 연구를 진행했는가?
    - 주요 결정은 무엇이었나?
    - 다음 세션에서 할 일은?
    """
    summary_text = await self.llm.call(prompt)

    return SessionSummary(
        id=str(uuid.uuid4()),
        session_start=self.start_time,
        session_end=datetime.now(),
        summary=summary_text,
        active_card_ids=[c.id for c in pm.active_cards.values()],
        key_decisions=self._extract_decisions(),
        next_steps=self._extract_next_steps()
    )
```

#### Step 4: Config 저장

Builder Agent가 세션 중에 새 Agent를 추가했을 수 있으므로, 업데이트된 Config를 YAML로 저장한다.

---

## 6. 비정상 종료 복구

### 6.1 복구 전략

```
[비정상 종료 (Ctrl+C, 크래시 등)]
    │
    ▼
[다음 세션 Startup]
    │
    ├── 1. Session Memory는 SQLite → 자동 복구 (트랜잭션 기반)
    │
    ├── 2. Research Card 상태 확인
    │   └── 마지막 commit된 상태까지 복원됨
    │
    ├── 3. Working Memory는 유실 (RAM)
    │   └── 마지막 flush 이후의 데이터 유실
    │
    ├── 4. Long-term Memory
    │   └── ChromaDB persist 주기에 따라 일부 유실 가능
    │
    └── 5. PM Agent에 복구 상태 전달
        └── "비정상 종료가 감지되었습니다. 마지막 상태: D2 단계."
```

### 6.2 데이터 유실 최소화

```python
class SessionManager:
    # 주기적 자동 저장 (configurable)
    AUTO_SAVE_INTERVAL = 300  # 5분

    async def _auto_save(self):
        """주기적으로 중요 데이터 저장"""
        while self.is_active:
            await asyncio.sleep(self.AUTO_SAVE_INTERVAL)
            # Research Card 상태만 빠르게 저장
            pm = self.registry.get("pm")
            for card in pm.active_cards.values():
                await self.memory.research_cards.save_card(card)
            # ChromaDB persist
            await self.memory.longterm.persist()
```

### 6.3 WAL 모드 (SQLite)

```python
# Session Memory 초기화 시 WAL 모드 활성화
async def init_db(self):
    async with aiosqlite.connect(self.db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA synchronous=NORMAL")
```

WAL(Write-Ahead Logging) 모드는 크래시 시에도 데이터 무결성을 보장한다.

---

## 7. CLI 연동 (`cli/main.py`)

### 7.1 주요 명령어

```
matsci-builder init       # 환경 감지 + 설정 파일 생성
matsci-builder run        # 대화형 세션 시작
matsci-builder status     # 현재 Research Card 상태 확인
matsci-builder cards      # 전체 Card 목록
matsci-builder config     # 설정 확인/수정
matsci-builder resume     # 마지막 세션 이어가기
```

### 7.2 `init` 명령 (`cli/init_wizard.py`)

```
matsci-builder init
    │
    ├── 1. 환경 감지
    │   └── EnvironmentDetector.detect_all()
    │       ├── mace: ✓ (v0.3.6)
    │       ├── chgnet: ✓ (v0.3.8)
    │       ├── pytorch: ✓ (v2.4.0, CUDA 12.4)
    │       ├── pyg: ✓ (v2.5.0)
    │       ├── vasp: ✗
    │       └── ...
    │
    ├── 2. 감지 결과 표시
    │   └── Rich Table로 보기 좋게 출력
    │
    ├── 3. 대화형 설정
    │   ├── 프로젝트 이름?
    │   ├── LLM 제공자? (Anthropic/OpenAI/Ollama)
    │   ├── API 키 환경변수 확인
    │   └── 추가 Agent 활성화/비활성화?
    │
    ├── 4. 권장 Agent 구성 제안
    │   └── "감지된 도구 기반으로 다음 Agent를 활성화합니다: ..."
    │
    └── 5. matsci-builder.yaml 생성
```

### 7.3 `run` 명령

```python
@app.command()
def run(
    config: str = Option("matsci-builder.yaml", help="설정 파일 경로"),
    verbose: bool = Option(False, help="상세 로그 출력"),
):
    """대화형 연구 세션 시작"""
    async def _run():
        session = SessionManager()
        try:
            await session.startup(config)
            await session.run_loop()
        except KeyboardInterrupt:
            console.print("[yellow]세션을 종료합니다...[/]")
        finally:
            await session.shutdown()

    asyncio.run(_run())
```

---

## 8. 세션 간 상태 전이 다이어그램

```
세션 1                        세션 2                        세션 3
─────────                    ─────────                    ─────────
Startup                      Startup                      Startup
  ├ Config 로드                ├ Config 로드                ├ Config 로드
  ├ Memory 초기화              ├ Memory 복원 ◄──────┐       ├ Memory 복원 ◄──────┐
  └ Agent 빌드                 ├ Card 복원          │       ├ Card 복원          │
                               └ "이전: D2 단계"    │       └ "이전: A1 단계"    │
Active                       Active                │     Active                │
  ├ Card 생성 (P1)             ├ D2 이어서 실행     │       ├ A1 이어서 실행     │
  ├ P1→P2→P3→P4               ├ D3→D4               │       ├ A2→A3→A4           │
  ├ D1→D2 (진행 중)           ├ C1→C2→C3→C4        │       ├ 완료!              │
  └ ...                        └ ...                │       └ 보고서 생성        │
                                                    │                           │
Shutdown                     Shutdown               │     Shutdown              │
  ├ Memory flush ─────────────────────────────────┘       ├ Memory flush ──────┘
  ├ Card 저장                  ├ Card 저장                  ├ Card 완료 저장
  ├ 세션 요약 저장             ├ 세션 요약 저장             ├ 세션 요약 저장
  └ Config 저장                └ Config 저장                └ Config 저장
```

---

## 9. 성능 고려사항

| 항목 | 설계 결정 | 이유 |
|------|-----------|------|
| SQLite WAL | 활성화 | 동시 읽기 성능 + 크래시 안전성 |
| ChromaDB persist | 주기적 (5분) | 즉시 persist는 느림 |
| Working Memory 최대 크기 | 1000 항목 | RAM 사용량 제한 |
| 세션 요약 | LLM 생성 | 다음 세션에서 빠른 컨텍스트 복원 |
| Agent 빌드 | Config 기반 선택적 | 불필요한 Agent 로드 방지 |
| Auto-save | 5분 간격 | 데이터 유실 vs I/O 부하 균형 |
