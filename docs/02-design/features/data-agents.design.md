# [Design] data-agents

- **Feature**: F09 data-agents
- **Date**: 2026-02-08

---

## 1. File Structure

```
src/matsci_builder/agents/data/
├── __init__.py          # 3 Agent export + AGENT_CLASS_MAP 등록
├── literature.py        # LiteratureAgent
├── data_scout.py        # DataScoutAgent
└── local_data.py        # LocalDataAgent

tests/test_agents/test_data/
├── __init__.py
├── test_literature.py   # 6 tests
├── test_data_scout.py   # 6 tests
└── test_local_data.py   # 7 tests
```

## 2. Class Design

### 2.1 LiteratureAgent (literature.py)

```python
class LiteratureAgent(BaseAgent):
    name = "literature"
    description = "논문을 검색하고 정보를 추출한다"
    category = "data"

    SUPPORTED_SOURCES = ["arxiv", "semantic_scholar"]

    def _register_tools(self) -> None:
        # search_papers, get_paper_details 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "search_papers" | "get_paper_details"

    async def search_papers(self, query: str, max_results: int = 10,
                           sources: list[str] | None = None) -> dict:
        # Returns {"papers": [...], "total": int, "query": str}

    async def _search_arxiv(self, query: str, max_results: int) -> list[dict]:
        # arXiv API 호출 (lazy import arxiv)

    async def _search_semantic_scholar(self, query: str, max_results: int) -> list[dict]:
        # Semantic Scholar API 호출 (aiohttp)

    async def get_paper_details(self, paper_id: str, source: str = "arxiv") -> dict:
        # Returns {"id", "title", "authors", "abstract", "url", "year"}
```

### 2.2 DataScoutAgent (data_scout.py)

```python
class DataScoutAgent(BaseAgent):
    name = "data_scout"
    description = "재료 데이터베이스에서 구조와 물성을 검색한다"
    category = "data"

    SUPPORTED_DATABASES = ["materials_project", "aflow"]

    def _register_tools(self) -> None:
        # search_materials, get_structure 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "search_materials" | "get_structure"

    async def search_materials(self, query: str, database: str = "materials_project",
                              max_results: int = 10) -> dict:
        # Returns {"materials": [...], "total": int, "database": str}

    async def _search_mp(self, query: str, max_results: int) -> list[dict]:
        # Materials Project API (mp_api.client.MPRester)

    async def _search_aflow(self, query: str, max_results: int) -> list[dict]:
        # AFLOW REST API (aiohttp)

    async def get_structure(self, material_id: str, database: str = "materials_project") -> dict:
        # Returns {"material_id", "formula", "structure_dict", "properties"}
```

### 2.3 LocalDataAgent (local_data.py)

```python
class LocalDataAgent(BaseAgent):
    name = "local_data"
    description = "로컬 파일을 파싱하여 구조 및 데이터를 추출한다"
    category = "data"

    SUPPORTED_EXTENSIONS = [".cif", ".vasp", ".poscar", ".csv", ".json"]

    def _register_tools(self) -> None:
        # parse_file, list_files, parse_directory 도구 등록

    async def execute(self, action: str, payload: dict) -> dict:
        # "parse_file" | "list_files" | "parse_directory"

    async def parse_file(self, path: str) -> dict:
        # Returns {"path", "format", "data", "metadata"}

    async def _parse_structure(self, path: str) -> dict:
        # pymatgen Structure.from_file() — lazy import

    async def _parse_csv(self, path: str) -> dict:
        # csv.DictReader

    async def _parse_json(self, path: str) -> dict:
        # json.load()

    async def list_files(self, directory: str, extensions: list[str] | None = None) -> dict:
        # Returns {"directory", "files": [...], "total": int}

    async def parse_directory(self, directory: str, extensions: list[str] | None = None) -> dict:
        # Returns {"directory", "results": [...], "total": int, "errors": int}
```

### 2.4 agents/data/__init__.py

```python
from matsci_builder.core.registry import AGENT_CLASS_MAP
from .literature import LiteratureAgent
from .data_scout import DataScoutAgent
from .local_data import LocalDataAgent

__all__ = ["LiteratureAgent", "DataScoutAgent", "LocalDataAgent"]

AGENT_CLASS_MAP.update({
    "literature": LiteratureAgent,
    "data_scout": DataScoutAgent,
    "local_data": LocalDataAgent,
})
```

## 3. Test Specifications

### test_literature.py (6 tests)
| ID | Test | Description |
|----|------|-------------|
| TL-01 | test_agent_name | name="literature" |
| TL-02 | test_agent_category | category="data" |
| TL-03 | test_execute_search_papers | execute("search_papers") 호출 |
| TL-04 | test_search_papers_returns_dict | papers 리스트 포함 dict |
| TL-05 | test_get_paper_details | 논문 상세 반환 |
| TL-06 | test_execute_unknown_action | 알 수 없는 action → error |

### test_data_scout.py (6 tests)
| ID | Test | Description |
|----|------|-------------|
| TD-01 | test_agent_name | name="data_scout" |
| TD-02 | test_agent_category | category="data" |
| TD-03 | test_execute_search_materials | execute("search_materials") 호출 |
| TD-04 | test_search_materials_returns_dict | materials 리스트 포함 dict |
| TD-05 | test_get_structure | 구조 정보 반환 |
| TD-06 | test_execute_unknown_action | 알 수 없는 action → error |

### test_local_data.py (7 tests)
| ID | Test | Description |
|----|------|-------------|
| TF-01 | test_agent_name | name="local_data" |
| TF-02 | test_agent_category | category="data" |
| TF-03 | test_parse_csv | CSV 파싱 |
| TF-04 | test_parse_json | JSON 파싱 |
| TF-05 | test_list_files | 파일 목록 조회 |
| TF-06 | test_parse_directory | 디렉토리 파싱 |
| TF-07 | test_execute_unknown_action | 알 수 없는 action → error |

## 4. Design Checklist (19 items)

| # | Category | Item | Count |
|---|----------|------|-------|
| 1 | literature.py | class + 6 methods | 7 |
| 2 | data_scout.py | class + 6 methods | 7 |
| 3 | local_data.py | class + 7 methods | 8 |
| 4 | __init__.py | 3 exports + AGENT_CLASS_MAP | 4 |
| 5 | test_literature.py | 6 tests | 6 |
| 6 | test_data_scout.py | 6 tests | 6 |
| 7 | test_local_data.py | 7 tests | 7 |
| | **Total** | | **45** |
