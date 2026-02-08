# [Plan] config-system

- **Feature**: F01 config-system
- **Date**: 2026-02-08
- **Author**: MatSci Team
- **Project**: matsci-agent-builder
- **Version**: 0.3.0

---

## 1. 개요

### 1.1 목적

MatSci Agent Builder의 **설정 시스템**을 구현한다. Pydantic v2 기반 스키마 정의, YAML 설정 파일 로드/저장/검증, 그리고 연구자 환경의 자동 감지 기능을 포함한다. 이 모듈은 전체 시스템의 기반이 되며, 다른 모든 모듈이 이 설정에 의존한다.

### 1.2 배경

- `matsci-builder init` 명령이 연구자의 환경(MLIP, DFT, ML 프레임워크)을 자동 감지
- 감지 결과를 기반으로 `matsci-builder.yaml` 설정 파일 생성
- 이후 모든 세션에서 이 YAML을 로드하여 Agent를 빌드

### 1.3 관련 문서

- [CLAUDE.md](../../CLAUDE.md) — 설정 스키마 섹션
- [architecture.md](../design/architecture.md) — 4.1 Config 시스템
- [session-lifecycle.md](../design/session-lifecycle.md) — Startup Step 1

---

## 2. 범위

### 2.1 In Scope

- [x] `config/schema.py` — Pydantic v2 스키마 (MatSciConfig 및 하위 모델)
- [x] `config/loader.py` — YAML 로드/저장/검증 (ConfigLoader)
- [x] `config/detector.py` — 환경 자동 감지 (EnvironmentDetector)
- [x] `config/__init__.py` — 모듈 public API 정의
- [x] `tests/test_config/` — 테스트 코드

### 2.2 Out of Scope

- CLI 인터페이스 (`cli/init_wizard.py`) → F06에서 구현
- Agent 빌드 로직 (`core/registry.py`) → F04에서 구현
- 메모리 설정의 실제 연결 (`memory/`) → F05에서 구현

---

## 3. 요구사항

### 3.1 기능 요구사항

| ID | 설명 | 우선순위 | 상태 |
|----|------|----------|------|
| FR-01 | MatSciConfig Pydantic v2 모델 정의 (CLAUDE.md 스키마 완전 구현) | P0 | 미구현 |
| FR-02 | 모든 하위 Config 모델 정의 (LLMConfig, SimulationConfig, MLConfig 등) | P0 | 미구현 |
| FR-03 | YAML 파일 로드 + Pydantic 검증 (ConfigLoader.load) | P0 | 미구현 |
| FR-04 | Config를 YAML로 저장 (ConfigLoader.save) | P0 | 미구현 |
| FR-05 | 환경변수에서 API 키 존재 여부 확인 (키 자체는 Config에 저장 안함) | P0 | 미구현 |
| FR-06 | EnvironmentDetector: 14개 도구 설치 감지 (subprocess 기반) | P0 | 미구현 |
| FR-07 | 감지 결과 기반 AgentsConfig 자동 생성 (suggest_agents) | P1 | 미구현 |
| FR-08 | Config 기본값 처리 (LLM=anthropic, model=claude-sonnet-4-20250514 등) | P1 | 미구현 |
| FR-09 | LLMConfig.fallback 체인 지원 (primary → fallback) | P2 | 미구현 |
| FR-10 | Config 머지 (기존 YAML + 새 감지 결과 합치기) | P2 | 미구현 |

### 3.2 비기능 요구사항

| 카테고리 | 기준 | 측정 방법 |
|----------|------|-----------|
| 타입 안전성 | 모든 함수에 type hint | ruff/mypy 검사 |
| 검증 | 잘못된 YAML 입력 시 명확한 에러 메시지 | Pydantic ValidationError |
| 성능 | Config 로드 < 100ms | pytest-benchmark |
| 감지 성능 | 환경 감지 < 30초 (14개 도구 병렬) | asyncio.gather |
| 보안 | API 키가 YAML 파일에 직접 저장되지 않음 | 코드 리뷰 |
| 코드 품질 | 파일당 300줄 이하 | wc -l |

---

## 4. 성공 기준

### 4.1 Definition of Done

- [ ] `schema.py`: MatSciConfig 및 모든 하위 모델이 Pydantic v2로 정의됨
- [ ] `loader.py`: YAML 파일 로드/저장/검증이 동작함
- [ ] `detector.py`: 최소 5개 도구(mace, chgnet, pytorch, ase, pymatgen) 감지 동작
- [ ] 테스트: 핵심 경로 커버 (schema 검증, loader 로드/저장, detector mock 테스트)
- [ ] 모든 테스트 통과 (`pytest tests/test_config/`)

### 4.2 품질 기준

- [ ] type hint 100% (모든 public 함수)
- [ ] docstring: 모든 클래스와 public 메서드
- [ ] ruff 린트 통과
- [ ] 파일당 300줄 이하

---

## 5. 리스크 및 대응

| 리스크 | 영향 | 가능성 | 대응 |
|--------|------|--------|------|
| Pydantic v2 호환 문제 | 중 | 낮음 | v2 문법(model_validator, ConfigDict) 확인 |
| subprocess 환경 감지 실패 (Windows/Linux 차이) | 중 | 중간 | platform별 분기, try/except 로 graceful degradation |
| YAML 직렬화 시 Pydantic 모델 → dict 변환 | 낮음 | 중간 | model_dump() 사용, custom serializer 필요 시 추가 |
| 선택적 의존성(MLIP 등)의 import 에러 | 중 | 높음 | detector에서만 subprocess로 확인, 본 코드에서는 import 안함 |

---

## 6. 아키텍처 고려사항

### 6.1 프로젝트 레벨

- **Enterprise** (Python 패키지, Multi-Agent 시스템)

### 6.2 핵심 설계 결정

| 결정 사항 | 선택 | 근거 |
|-----------|------|------|
| 스키마 검증 | Pydantic v2 BaseModel | CLAUDE.md 명시, 강력한 타입 검증 |
| 설정 포맷 | YAML | 사람이 읽기 편함, 계층 구조 표현에 적합 |
| 환경 감지 | subprocess (asyncio) | 각 패키지를 직접 import하지 않고 독립적으로 감지 |
| API 키 저장 | 환경변수 이름만 저장 | 보안: YAML에 비밀 정보 노출 방지 |

### 6.3 파일 구조

```
src/matsci_builder/config/
├── __init__.py          # ConfigLoader, MatSciConfig, EnvironmentDetector export
├── schema.py            # Pydantic v2 스키마 (~200줄)
├── loader.py            # YAML 로드/저장/검증 (~100줄)
└── detector.py          # 환경 자동 감지 (~150줄)

tests/test_config/
├── __init__.py
├── test_schema.py       # 스키마 검증 테스트
├── test_loader.py       # 로드/저장 테스트
└── test_detector.py     # 감지 테스트 (mock 기반)
```

---

## 7. 컨벤션 사전 확인

### 7.1 프로젝트 컨벤션

- [x] Python 3.10+ (pyproject.toml에 `requires-python = ">=3.10"`)
- [x] Pydantic v2 (dependencies에 `pydantic>=2.0`)
- [x] PyYAML (dependencies에 `pyyaml>=6.0`)
- [x] ruff 린터 설정 (pyproject.toml에 `target-version = "py310"`, `line-length = 100`)
- [x] pytest + pytest-asyncio (dev dependencies)

### 7.2 코딩 컨벤션 (CLAUDE.md)

- Type hints 필수
- Async 우선 (Agent 관련)
- Google style docstring
- 파일당 300줄 이하
- structlog 사용

### 7.3 환경 변수

| 변수 | 용도 | 필수 |
|------|------|------|
| `ANTHROPIC_API_KEY` | Anthropic Claude API | Config에서 확인 |
| `OPENAI_API_KEY` | OpenAI API (fallback) | 선택적 |
| `MP_API_KEY` | Materials Project API | 선택적 |

---

## 8. 구현 순서

```
1. schema.py    ← 가장 먼저 (다른 모듈의 타입 의존성)
2. loader.py    ← schema.py 사용
3. detector.py  ← schema.py의 AgentsConfig 사용
4. __init__.py  ← public API export
5. tests/       ← 각 모듈 테스트
```

---

## 9. 다음 단계

- [ ] Plan 승인 후 → `/pdca design config-system` 으로 Design 문서 작성
- [ ] Design 승인 후 → 구현 시작 (schema.py → loader.py → detector.py)
- [ ] 구현 완료 후 → `/pdca analyze config-system` 으로 Gap Analysis

---

## 10. 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 1.0 | 2026-02-08 | 최초 작성 |
