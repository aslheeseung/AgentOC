# [Plan] core-agent

- **Feature**: F02 core-agent
- **Date**: 2026-02-08
- **Author**: MatSci Team
- **Project**: matsci-agent-builder
- **Version**: 0.3.0
- **Dependencies**: F01 config-system (completed, 98%)

---

## 1. Overview

### 1.1 Purpose

MatSci Agent Builder의 **핵심 에이전트 인프라**를 구현한다. 모든 Agent의 부모 클래스인 `BaseAgent`와 LLM API 호출을 추상화하는 `LLMProvider` 계층을 포함한다. 이 두 모듈은 이후 모든 Agent 구현(F08~F12)과 Tool 시스템(F03), Message/Registry(F04)의 기반이 된다.

### 1.2 Background

- 모든 Agent는 `BaseAgent`를 상속하여 통일된 인터페이스를 제공
- LLM 호출은 `LLMProvider` 추상화를 통해 Anthropic/OpenAI/Ollama 간 전환 가능
- Config-Driven 아키텍처: `LLMConfig`에 따라 적절한 Provider가 생성됨

### 1.3 Related Documents

- [CLAUDE.md](../../CLAUDE.md) -- BaseAgent, LLMProvider 섹션
- [architecture.md](../../design/architecture.md) -- 4.2, 4.5 섹션
- [config-system.plan.md](config-system.plan.md) -- F01 (완료)

---

## 2. Scope

### 2.1 In Scope

- [x] `core/base_agent.py` -- BaseAgent 추상 클래스
- [x] `core/llm_provider.py` -- LLMProvider 추상 클래스 + 3개 구현체 + Factory
- [x] `core/__init__.py` -- 모듈 public API 정의
- [x] `tests/test_core/test_base_agent.py` -- BaseAgent 테스트
- [x] `tests/test_core/test_llm_provider.py` -- LLMProvider 테스트

### 2.2 Out of Scope

- `core/tools.py` (@tool 데코레이터) -> F03
- `core/message.py` (AgentMessage 프로토콜) -> F04
- `core/registry.py` (AgentRegistry) -> F04
- `core/session.py` (SessionManager) -> F06
- 실제 Agent 구현 (PM, Planner 등) -> F08

---

## 3. Requirements

### 3.1 Functional Requirements

| ID | Description | Priority | Status |
|----|-------------|----------|--------|
| FR-01 | BaseAgent ABC 정의: name, description, category 속성 | P0 | - |
| FR-02 | BaseAgent.__init__: llm, config, memory를 DI로 주입 | P0 | - |
| FR-03 | BaseAgent.execute(): async 추상 메서드 (메시지 입출력) | P0 | - |
| FR-04 | BaseAgent._register_tools(): 추상 메서드 (각 Agent별 도구 등록) | P0 | - |
| FR-05 | BaseAgent.call_llm(): LLM 호출 공통 메서드 (도구 사용 포함) | P0 | - |
| FR-06 | BaseAgent.get_capabilities(): Router용 역량 정보 반환 | P1 | - |
| FR-07 | LLMProvider ABC: generate(), generate_with_tools() 추상 메서드 | P0 | - |
| FR-08 | AnthropicProvider: Claude API 구현 (anthropic SDK) | P0 | - |
| FR-09 | OpenAIProvider: OpenAI API 구현 (openai SDK) | P0 | - |
| FR-10 | OllamaProvider: Ollama 로컬 API 구현 | P1 | - |
| FR-11 | LLMProviderFactory.create(): LLMConfig -> 적절한 Provider 생성 | P0 | - |
| FR-12 | Fallback 체인: primary 실패 시 fallback Provider로 자동 전환 | P1 | - |
| FR-13 | 토큰 사용량 추적: 호출당 입출력 토큰 수 기록 | P2 | - |

### 3.2 Non-Functional Requirements

| Category | Criteria | Measurement |
|----------|----------|-------------|
| Type Safety | All functions have type hints | ruff/mypy |
| Async | Agent execute, LLM generate are all async | code review |
| Error Handling | LLM API failure -> graceful degradation (fallback) | pytest |
| Logging | structlog with agent/provider context | code review |
| Security | API keys from env vars only, never hardcoded | code review |
| Code Size | Each file <= 300 lines | wc -l |

---

## 4. Success Criteria

### 4.1 Definition of Done

- [ ] `base_agent.py`: BaseAgent ABC with all abstract/concrete methods
- [ ] `llm_provider.py`: LLMProvider ABC + 3 implementations + Factory
- [ ] Tests: BaseAgent concrete subclass test, LLMProvider mock test, Factory test
- [ ] All tests pass (`pytest tests/test_core/`)

### 4.2 Quality Criteria

- [ ] Type hints 100%
- [ ] Docstring: all classes and public methods (Google style)
- [ ] structlog usage for logging
- [ ] Each file <= 300 lines

---

## 5. Risks and Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| MemoryStore/ToolRegistry/AgentMessage not yet implemented | Medium | High | TYPE_CHECKING import + Protocol/placeholder for now |
| anthropic/openai SDK breaking changes | Low | Low | Pin versions in pyproject.toml |
| Ollama API availability | Low | Medium | OllamaProvider as optional, graceful error |
| BaseAgent too tightly coupled | Medium | Low | Minimal abstract methods, DI pattern |

---

## 6. Architecture Considerations

### 6.1 Forward References

BaseAgent references types not yet implemented (F03, F04, F05). Strategy:
- Use `TYPE_CHECKING` for forward references
- Define minimal Protocol/placeholder where needed
- Full integration when dependent Features are completed

### 6.2 File Structure

```
src/matsci_builder/core/
├── __init__.py          # BaseAgent, LLMProvider exports
├── base_agent.py        # BaseAgent ABC (~100 lines)
└── llm_provider.py      # LLMProvider + 3 providers + Factory (~250 lines)

tests/test_core/
├── __init__.py
├── test_base_agent.py   # BaseAgent concrete subclass tests
└── test_llm_provider.py # Provider + Factory tests
```

---

## 7. Implementation Order

```
1. llm_provider.py  <- no dependency on other core modules
2. base_agent.py    <- uses LLMProvider
3. __init__.py      <- public API export
4. tests/           <- test both modules
```

---

## 8. Next Steps

- [ ] Plan approved -> `/pdca design core-agent`
- [ ] Design approved -> implementation
- [ ] Implementation -> `/pdca analyze core-agent`
