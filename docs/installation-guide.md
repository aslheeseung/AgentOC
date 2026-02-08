# MatSci Agent Builder - 설치 & 실행 가이드

> 버전: 0.3.0 | 작성일: 2026-02-08 | Python 3.10+

---

## 1. 사전 준비

Python 3.10 이상이 설치되어 있어야 합니다.

```
python --version
```

---

## 2. 프로젝트 클론 & 가상환경 생성

```
cd matsci-agent-builder

python -m venv .venv
```

가상환경 활성화:

- Windows:   .venv\Scripts\activate
- Mac/Linux: source .venv/bin/activate

---

## 3. 패키지 설치

기본 설치 (개발 의존성 포함):

```
pip install -e ".[dev]"
```

ML 기능(PyTorch, PyG, Optuna)도 사용할 경우:

```
pip install -e ".[dev,ml]"
```

### 설치되는 주요 의존성

| 패키지       | 용도                          |
|-------------|-------------------------------|
| pydantic    | 설정 스키마 검증                |
| pyyaml      | YAML 설정 파일 처리             |
| typer + rich| CLI 인터페이스                  |
| structlog   | 구조화 로깅                    |
| anthropic   | Claude API (기본 LLM)          |
| openai      | OpenAI API (fallback LLM)     |
| chromadb    | 벡터 스토어 (장기 메모리)        |
| aiosqlite   | 세션 메모리 (SQLite)            |
| networkx    | DAG 실행 그래프                 |
| pymatgen    | 결정 구조 처리                  |
| ase         | 원자 시뮬레이션 환경             |

---

## 4. 환경 변수 설정

LLM API 키를 설정합니다. (최소 하나 필요)

Windows:

```
set ANTHROPIC_API_KEY=sk-ant-여기에키입력
```

Mac/Linux:

```
export ANTHROPIC_API_KEY=sk-ant-여기에키입력
```

OpenAI를 사용할 경우:

```
set OPENAI_API_KEY=sk-여기에키입력
```

---

## 5. CLI 명령어 전체 목록

| 명령                        | 설명                              |
|----------------------------|-----------------------------------|
| matsci-builder --version   | 버전 확인                          |
| matsci-builder init        | 환경 감지 + 설정 파일 생성           |
| matsci-builder config      | 설정 파일 내용 표시                  |
| matsci-builder run         | 대화형 연구 세션 시작                |
| matsci-builder status      | 활성 Research Card 상태 표시        |
| matsci-builder analyze     | 에이전트 소스 코드 분석              |
| matsci-builder integrate   | 에이전트 자동 발견/검증/등록          |

---

## 6. 처음 실행 순서

### Step 1: 환경 감지 + 설정 파일 생성

```
matsci-builder init
```

시스템에 설치된 도구(MACE, CHGNet, ASE, PyTorch 등)를
자동 감지하고 matsci-builder.yaml 설정 파일을 생성합니다.

옵션:
  -o, --output  출력 파일 경로 (기본: matsci-builder.yaml)


### Step 2: 설정 확인

```
matsci-builder config
```

생성된 YAML 설정 파일의 내용을 확인합니다.

옵션:
  -c, --config  설정 파일 경로 (기본: matsci-builder.yaml)


### Step 3: 에이전트 분석 (선택)

```
matsci-builder analyze src/matsci_builder/agents
```

설치된 에이전트의 이름, 카테고리, 도구, 액션을 확인합니다.

옵션:
  -r / -R               하위 디렉토리 포함/제외 (기본: 포함)
  --validate/--no-validate  검증 실행 여부 (기본: 실행)

출력 예시:

  +--------------------+----------+-------+---------+
  | Class              | Name     | Tools | Actions |
  +--------------------+----------+-------+---------+
  | MLIPRunnerAgent    | mlip_run | 3     | 3       |
  | TrainingAgent      | training | 3     | 3       |
  | ...                | ...      | ...   | ...     |
  +--------------------+----------+-------+---------+


### Step 4: 에이전트 자동 등록 (선택 - 커스텀 에이전트 추가 시)

먼저 dry-run으로 확인:

```
matsci-builder integrate src/matsci_builder/agents --dry-run
```

실제 등록:

```
matsci-builder integrate src/matsci_builder/agents
```

옵션:
  -c, --config   설정 파일 경로 (기본: matsci-builder.yaml)
  --dry-run      실제 등록 없이 결과만 표시


### Step 5: 연구 세션 시작

```
matsci-builder run
```

대화형 세션이 시작됩니다.
세션 내에서 자연어로 연구 질문을 입력하면
에이전트가 자동으로 파이프라인을 구성합니다.

옵션:
  -c, --config   설정 파일 경로 (기본: matsci-builder.yaml)
  --verbose      상세 로그 출력

세션 내 명령:
  /help    도움말
  /exit    세션 종료


### Step 6: 상태 확인

```
matsci-builder status
```

활성 Research Card의 PDCA 진행 상태를 표시합니다.

---

## 7. 테스트 실행

전체 테스트:

```
python -m pytest --tb=short -q
```

특정 모듈만:

```
python -m pytest tests/test_core/ -v
python -m pytest tests/test_core/test_analyzer.py -v
```

---

## 8. 빠른 시작 요약 (복사해서 바로 실행)

```
cd matsci-agent-builder
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
set ANTHROPIC_API_KEY=sk-ant-여기에키입력
matsci-builder init
matsci-builder run
```

---

## 9. 문제 해결

| 증상                         | 해결                                    |
|-----------------------------|----------------------------------------|
| matsci-builder 명령 못 찾음   | pip install -e ".[dev]" 재실행           |
| API 키 오류                  | 환경 변수 설정 확인 (set/export)           |
| import 오류                  | 가상환경 활성화 확인                       |
| chromadb 설치 실패            | pip install --upgrade pip 후 재시도       |
| CUDA 관련 오류               | torch를 CUDA 버전에 맞게 별도 설치         |

---

## 10. 프로젝트 구조 참고

```
matsci-agent-builder/
  CLAUDE.md               아키텍처 + 구현 지시서
  pyproject.toml           패키지 설정
  matsci-builder.yaml      (init 후 생성) 환경 설정

  src/matsci_builder/
    cli/                   CLI 인터페이스
    config/                설정 관리
    core/                  핵심 인프라 (Agent, LLM, Registry)
    memory/                3-tier 메모리 시스템
    agents/                Agent 구현
      core/                PM, Planner, Router, Builder
      data/                문헌/데이터 검색
      simulation/          MLIP MD, 구조 생성, DFT
      ml/                  ML 학습/평가/HPO
      analysis/            물성 분석, 물리 검증
      output/              보고서 생성
    knowledge/             도메인 지식 (YAML)
    pdca/                  PDCA 사이클 엔진

  tests/                   테스트
  docs/                    설계 문서
```
