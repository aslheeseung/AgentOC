# [Plan] analysis-output

- **Feature**: F12 analysis-output
- **Phase**: Phase 4 (Analysis + Output + Polish)
- **Dependencies**: F08~F11 전체
- **Modules**: property.py, validator.py, report.py, Knowledge YAML files

---

## 1. Overview

분석/출력/지식기반을 구현한다:
- **PropertyAnalyzerAgent**: 물성 분석 (RDF, MSD, 포논 등)
- **ValidatorAgent**: 물리 검증 (규칙 기반 sanity check)
- **ReportWriterAgent**: 연구 보고서 생성
- **Knowledge Base YAML**: MLIP 모델 DB, 검증 규칙, 원소 물성, 벤치마크

## 2. Functional Requirements

### FR-01 ~ FR-05: PropertyAnalyzerAgent
| ID | 요구사항 |
|----|---------|
| FR-01 | BaseAgent 상속, name="property_analyzer", category="analysis" |
| FR-02 | execute() action: "analyze_rdf", "analyze_msd", "analyze_phonon", "compute_property" |
| FR-03 | analyze_rdf(trajectory, r_max, n_bins) — RDF 계산 |
| FR-04 | analyze_msd(trajectory) — MSD 계산 |
| FR-05 | compute_property(structure_dict, property_name) — 일반 물성 계산 |

### FR-06 ~ FR-10: ValidatorAgent
| ID | 요구사항 |
|----|---------|
| FR-06 | BaseAgent 상속, name="validator", category="analysis" |
| FR-07 | execute() action: "validate_structure", "validate_energy", "validate_forces" |
| FR-08 | validate_structure(structure_dict) — 구조 검증 (거리, 대칭 등) |
| FR-09 | validate_energy(energy, formula, reference) — 에너지 범위 검증 |
| FR-10 | validate_forces(forces, threshold) — 힘 크기 검증 |

### FR-11 ~ FR-14: ReportWriterAgent
| ID | 요구사항 |
|----|---------|
| FR-11 | BaseAgent 상속, name="report_writer", category="output" |
| FR-12 | execute() action: "generate_report", "generate_summary" |
| FR-13 | generate_report(card_id, sections) — 전체 보고서 |
| FR-14 | generate_summary(card_id) — 요약 |

### FR-15 ~ FR-18: Knowledge Base YAML
| ID | 요구사항 |
|----|---------|
| FR-15 | mlip_models.yaml — 6개 MLIP 모델 사양 |
| FR-16 | validation_rules.yaml — 물리 검증 규칙 |
| FR-17 | element_properties.yaml — 원소별 기본 물성 |
| FR-18 | benchmarks.yaml — Matbench Discovery 데이터 |

### FR-19 ~ FR-22: 패키지 + 등록
| ID | 요구사항 |
|----|---------|
| FR-19 | agents/analysis/__init__.py에서 2개 Agent export |
| FR-20 | agents/output/__init__.py에서 1개 Agent export |
| FR-21 | AGENT_CLASS_MAP에 property_analyzer, validator, report_writer 등록 |
| FR-22 | 테스트 3개 + knowledge 로드 테스트 1개 |

## 3. Test Plan

| 테스트 파일 | 항목 수 |
|------------|---------|
| test_property.py | 6 |
| test_validator.py | 7 |
| test_report.py | 5 |
| test_knowledge.py | 5 |
| **Total** | **23** |
