# [Plan] data-agents

- **Feature**: F09 data-agents
- **Phase**: Phase 3 (Domain Agents)
- **Dependencies**: F08 core-agents
- **Modules**: literature.py, data_scout.py, local_data.py

---

## 1. Overview

3개 Data Agent를 구현한다:
- **LiteratureAgent**: arXiv, Semantic Scholar API 기반 논문 검색
- **DataScoutAgent**: Materials Project, AFLOW 데이터베이스 검색
- **LocalDataAgent**: 로컬 파일 파싱 (CIF, POSCAR, CSV, JSON)

## 2. Functional Requirements

### FR-01 ~ FR-05: LiteratureAgent
| ID | 요구사항 |
|----|---------|
| FR-01 | BaseAgent 상속, name="literature", category="data" |
| FR-02 | execute() action: "search_papers", "get_paper_details" |
| FR-03 | search_papers(query, max_results, sources) — arXiv/Semantic Scholar 검색 |
| FR-04 | get_paper_details(paper_id, source) — 논문 상세 정보 |
| FR-05 | _register_tools()에 search_papers, get_paper_details 도구 등록 |

### FR-06 ~ FR-10: DataScoutAgent
| ID | 요구사항 |
|----|---------|
| FR-06 | BaseAgent 상속, name="data_scout", category="data" |
| FR-07 | execute() action: "search_materials", "get_structure" |
| FR-08 | search_materials(query, database, max_results) — MP/AFLOW 검색 |
| FR-09 | get_structure(material_id, database) — 구조 데이터 조회 |
| FR-10 | _register_tools()에 search_materials, get_structure 도구 등록 |

### FR-11 ~ FR-15: LocalDataAgent
| ID | 요구사항 |
|----|---------|
| FR-11 | BaseAgent 상속, name="local_data", category="data" |
| FR-12 | execute() action: "parse_file", "list_files", "parse_directory" |
| FR-13 | parse_file(path) — CIF/POSCAR/CSV/JSON 파싱 |
| FR-14 | list_files(directory, extensions) — 파일 목록 조회 |
| FR-15 | parse_directory(directory, extensions) — 디렉토리 전체 파싱 |

### FR-16 ~ FR-18: 패키지 + 등록
| ID | 요구사항 |
|----|---------|
| FR-16 | agents/data/__init__.py에서 3개 Agent export |
| FR-17 | AGENT_CLASS_MAP에 literature, data_scout, local_data 등록 |
| FR-18 | 테스트 3개 파일 (test_literature, test_data_scout, test_local_data) |

## 3. Non-Functional Requirements

- 외부 API (arXiv, Semantic Scholar, Materials Project) 호출은 lazy import + mock으로 처리
- 실제 API 키가 없어도 테스트 가능해야 함
- 각 파일 300줄 이하
- async/await, type hints, Google docstring, structlog

## 4. Test Plan

| 테스트 파일 | 항목 수 | 주요 테스트 |
|------------|---------|-----------|
| test_literature.py | 6 | name/category, execute, search_papers, get_paper_details, tool 등록 |
| test_data_scout.py | 6 | name/category, execute, search_materials, get_structure, tool 등록 |
| test_local_data.py | 7 | name/category, execute, parse_file (CIF/CSV/JSON), list_files, parse_directory |
