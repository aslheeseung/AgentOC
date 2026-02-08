# [Analysis] analysis-output

- **Feature**: F12 analysis-output
- **Date**: 2026-02-08
- **Match Rate**: 100% (49/49)

---

## Gap Analysis

| # | Design Item | Status | File |
|---|-------------|--------|------|
| 1 | PropertyAnalyzerAgent class | OK | property.py |
| 2 | name="property_analyzer" | OK | property.py:25 |
| 3 | category="analysis" | OK | property.py:27 |
| 4 | _register_tools (3 tools) | OK | property.py:29-66 |
| 5 | execute() action dispatch | OK | property.py:68-93 |
| 6 | analyze_rdf() | OK | property.py:95-124 |
| 7 | analyze_msd() | OK | property.py:126-145 |
| 8 | compute_property() | OK | property.py:147-168 |
| 9 | ValidatorAgent class | OK | validator.py |
| 10 | name="validator" | OK | validator.py:33 |
| 11 | category="analysis" | OK | validator.py:35 |
| 12 | _register_tools (3 tools) | OK | validator.py:37-74 |
| 13 | execute() action dispatch | OK | validator.py:76-101 |
| 14 | validate_structure() | OK | validator.py:103-164 |
| 15 | validate_energy() | OK | validator.py:166-198 |
| 16 | validate_forces() | OK | validator.py:200-240 |
| 17 | _DEFAULT_ENERGY_RANGE | OK | validator.py:20 |
| 18 | _DEFAULT_MIN_DISTANCE | OK | validator.py:23 |
| 19 | ReportWriterAgent class | OK | report.py |
| 20 | name="report_writer" | OK | report.py:35 |
| 21 | category="output" | OK | report.py:37 |
| 22 | _register_tools (2 tools) | OK | report.py:39-63 |
| 23 | execute() action dispatch | OK | report.py:65-84 |
| 24 | generate_report() | OK | report.py:86-117 |
| 25 | generate_summary() | OK | report.py:119-137 |
| 26 | DEFAULT_SECTIONS | OK | report.py:19-25 |
| 27 | load_knowledge() | OK | knowledge/__init__.py:17-35 |
| 28 | list_knowledge() | OK | knowledge/__init__.py:38-44 |
| 29 | mlip_models.yaml (6 models) | OK | knowledge/mlip_models.yaml |
| 30 | validation_rules.yaml (4 categories) | OK | knowledge/validation_rules.yaml |
| 31 | element_properties.yaml (20 elements) | OK | knowledge/element_properties.yaml |
| 32 | benchmarks.yaml (2 benchmarks) | OK | knowledge/benchmarks.yaml |
| 33 | analysis/__init__.py exports | OK | analysis/__init__.py |
| 34 | AGENT_CLASS_MAP: property_analyzer | OK | analysis/__init__.py:18 |
| 35 | AGENT_CLASS_MAP: validator | OK | analysis/__init__.py:19 |
| 36 | output/__init__.py exports | OK | output/__init__.py |
| 37 | AGENT_CLASS_MAP: report_writer | OK | output/__init__.py:14 |
| 38 | test_property: test_agent_name | OK | test_property.py |
| 39 | test_property: test_agent_category | OK | test_property.py |
| 40 | test_property: test_analyze_rdf | OK | test_property.py |
| 41 | test_property: test_analyze_msd | OK | test_property.py |
| 42 | test_property: test_compute_property | OK | test_property.py |
| 43 | test_property: test_execute_unknown | OK | test_property.py |
| 44 | test_validator: 7 tests | OK | test_validator.py |
| 45 | test_report: 5 tests | OK | test_report.py |
| 46 | test_knowledge: test_load_mlip_models | OK | test_knowledge.py |
| 47 | test_knowledge: test_load_validation_rules | OK | test_knowledge.py |
| 48 | test_knowledge: test_load_element_properties | OK | test_knowledge.py |
| 49 | test_knowledge: test_list_knowledge | OK | test_knowledge.py |

## Summary

- **Total items**: 49
- **Matched**: 49
- **Gaps**: 0
- **Match Rate**: 100%
