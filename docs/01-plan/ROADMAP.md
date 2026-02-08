# MatSci Agent Builder — PDCA 로드맵

## 개요

CLAUDE.md의 39개 모듈을 **12개 PDCA Feature**로 그룹화하여 체계적으로 구현한다.
각 Feature는 독립적인 PDCA 사이클(Plan → Design → Do → Check)을 거친다.

## Feature 의존 관계

```
Phase 1: Foundation
  ┌─────────────┐
  │ F01: config  │  config/schema.py, loader.py, detector.py
  │    -system   │
  └──────┬──────┘
         │
  ┌──────▼──────┐  ┌──────────────┐
  │ F02: core   │  │ F03: tool    │  base_agent.py, llm_provider.py
  │    -agent   │  │    -system   │  tools.py
  └──────┬──────┘  └──────┬──────┘
         │                │
  ┌──────▼────────────────▼──┐
  │ F04: message-registry    │  message.py, registry.py
  └──────────┬───────────────┘
             │
  ┌──────────▼───────────────┐
  │ F05: memory-system       │  store.py, working.py, session_mem.py,
  └──────────┬───────────────┘  longterm.py, research_card.py
             │
  ┌──────────▼───────────────┐
  │ F06: session-cli         │  session.py, main.py, init_wizard.py
  └──────────┬───────────────┘
             │
Phase 2: Core Agents
  ┌──────────▼───────────────┐
  │ F07: pdca-engine         │  cycle.py, hypothesis.py, decision.py
  └──────────┬───────────────┘
             │
  ┌──────────▼───────────────┐
  │ F08: core-agents         │  planner.py, router.py, builder.py,
  └──────────┬───────────────┘  pm_agent.py
             │
Phase 3: Domain Agents
  ┌──────────▼──────┐  ┌────────────────┐  ┌────────────────┐
  │ F09: data       │  │ F10: simulation│  │ F11: ml        │
  │    -agents      │  │    -agents     │  │    -agents     │
  └─────────────────┘  └────────────────┘  └────────────────┘
  literature.py         mlip_runner.py       dataset.py
  data_scout.py         structure.py         training.py
  local_data.py         dft_runner.py        evaluation.py
                                             hpo.py
                                             active_learn.py
                                             generative.py

Phase 4: Analysis + Output + Polish
  ┌──────────────────────────────────────────────────────┐
  │ F12: analysis-output                                  │
  │   property.py, validator.py, report.py               │
  │   + Knowledge Base YAML + 테스트 코드                 │
  └──────────────────────────────────────────────────────┘
```

## Feature 목록

### Phase 1: Foundation (기반)

| Feature ID | 이름 | 모듈 | 의존성 |
|------------|------|------|--------|
| **F01** | `config-system` | schema.py, loader.py, detector.py | 없음 (시작점) |
| **F02** | `core-agent` | base_agent.py, llm_provider.py | F01 |
| **F03** | `tool-system` | tools.py | F02 |
| **F04** | `message-registry` | message.py, registry.py | F02, F03 |
| **F05** | `memory-system` | store.py, working.py, session_mem.py, longterm.py, research_card.py | F01 |
| **F06** | `session-cli` | session.py, main.py, init_wizard.py | F01~F05 전부 |

### Phase 2: Core Agents (핵심 에이전트)

| Feature ID | 이름 | 모듈 | 의존성 |
|------------|------|------|--------|
| **F07** | `pdca-engine` | cycle.py, hypothesis.py, decision.py | F05 |
| **F08** | `core-agents` | planner.py, router.py, builder.py, pm_agent.py | F04, F07 |

### Phase 3: Domain Agents (도메인 에이전트)

| Feature ID | 이름 | 모듈 | 의존성 |
|------------|------|------|--------|
| **F09** | `data-agents` | literature.py, data_scout.py, local_data.py | F08 |
| **F10** | `simulation-agents` | mlip_runner.py, structure.py, dft_runner.py | F08 |
| **F11** | `ml-agents` | dataset.py, training.py, evaluation.py, hpo.py, active_learn.py, generative.py | F08, F10 |

### Phase 4: Analysis + Output + Polish

| Feature ID | 이름 | 모듈 | 의존성 |
|------------|------|------|--------|
| **F12** | `analysis-output` | property.py, validator.py, report.py, Knowledge YAML, tests | F08~F11 |

## 진행 상태 추적

| Feature | Plan | Design | Do | Check | Status |
|---------|:----:|:------:|:--:|:-----:|--------|
| F01: config-system | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 98% | **완료** |
| F02: core-agent | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F03: tool-system | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F04: message-registry | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F05: memory-system | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F06: session-cli | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F07: pdca-engine | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F08: core-agents | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F09: data-agents | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F10: simulation-agents | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F11: ml-agents | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |
| F12: analysis-output | :white_check_mark: | :white_check_mark: | :white_check_mark: | :white_check_mark: 100% | **완료** |

## 구현 규칙

1. **순서 준수**: 의존 관계에 따라 F01 → F02 → ... 순서로 진행
2. **PDCA 사이클**: 각 Feature마다 Plan → Design → Do → Check(Gap Analysis)
3. **Check 기준**: Gap Analysis Match Rate >= 90% 달성 시 다음 Feature로
4. **코딩 규칙**: CLAUDE.md의 코딩 규칙 준수 (type hints, async, pydantic v2, 300줄 이하)
5. **테스트**: 각 Feature에 대응하는 pytest 작성
