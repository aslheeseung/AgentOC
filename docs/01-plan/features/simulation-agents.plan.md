# [Plan] simulation-agents

- **Feature**: F10 simulation-agents
- **Phase**: Phase 3 (Domain Agents)
- **Dependencies**: F08 core-agents
- **Modules**: mlip_runner.py, structure.py, dft_runner.py

---

## 1. Overview

3개 Simulation Agent를 구현한다:
- **MLIPRunnerAgent**: MACE/CHGNet/SevenNet 등 MLIP MD 실행
- **StructureBuilderAgent**: 초셀, 결함, 도핑, 슬랩 구조 생성
- **DFTRunnerAgent**: VASP/QE 등 DFT 계산 실행

## 2. Functional Requirements

### FR-01 ~ FR-06: MLIPRunnerAgent
| ID | 요구사항 |
|----|---------|
| FR-01 | BaseAgent 상속, name="mlip_runner", category="simulation" |
| FR-02 | execute() action: "run_md", "single_point", "optimize" |
| FR-03 | run_md(structure, model, steps, temperature) — MD 시뮬레이션 |
| FR-04 | single_point(structure, model) — 단일점 에너지 계산 |
| FR-05 | optimize(structure, model, fmax) — 구조 최적화 |
| FR-06 | _register_tools()에 3개 도구 등록 |

### FR-07 ~ FR-12: StructureBuilderAgent
| ID | 요구사항 |
|----|---------|
| FR-07 | BaseAgent 상속, name="structure_builder", category="simulation" |
| FR-08 | execute() action: "build_supercell", "create_defect", "create_slab", "apply_doping" |
| FR-09 | build_supercell(structure, scaling_matrix) — 초셀 생성 |
| FR-10 | create_defect(structure, defect_type, site_index) — 결함 생성 |
| FR-11 | create_slab(structure, miller_index, min_thickness) — 슬랩 생성 |
| FR-12 | apply_doping(structure, dopant, site_index) — 도핑 |

### FR-13 ~ FR-17: DFTRunnerAgent
| ID | 요구사항 |
|----|---------|
| FR-13 | BaseAgent 상속, name="dft_runner", category="simulation" |
| FR-14 | execute() action: "run_calculation", "check_status" |
| FR-15 | run_calculation(structure, code, params) — DFT 계산 실행 |
| FR-16 | check_status(job_id) — 작업 상태 확인 |
| FR-17 | _register_tools()에 2개 도구 등록 |

### FR-18 ~ FR-20: 패키지 + 등록
| ID | 요구사항 |
|----|---------|
| FR-18 | agents/simulation/__init__.py에서 3개 Agent export |
| FR-19 | AGENT_CLASS_MAP에 mlip_runner, structure_builder, dft_runner 등록 |
| FR-20 | 테스트 3개 파일 |

## 3. Test Plan

| 테스트 파일 | 항목 수 | 주요 테스트 |
|------------|---------|-----------|
| test_mlip_runner.py | 7 | name/category, execute, run_md, single_point, optimize, tools |
| test_structure.py | 7 | name/category, build_supercell, create_defect, create_slab, apply_doping |
| test_dft_runner.py | 6 | name/category, run_calculation, check_status, tools |
