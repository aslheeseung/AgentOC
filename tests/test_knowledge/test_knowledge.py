"""Knowledge Base 로드 테스트."""

from __future__ import annotations

import pytest

from matsci_builder.knowledge import list_knowledge, load_knowledge


# TK-01
def test_load_mlip_models():
    data = load_knowledge("mlip_models")
    assert "models" in data
    models = data["models"]
    assert len(models) == 6
    assert "mace-mp-0" in models
    assert "chgnet" in models
    for model in models.values():
        assert "name" in model
        assert "type" in model
        assert "energy_mae_mev" in model


# TK-02
def test_load_validation_rules():
    data = load_knowledge("validation_rules")
    assert "categories" in data
    cats = data["categories"]
    assert "structure" in cats
    assert "energy" in cats
    assert "forces" in cats
    assert "stress" in cats
    for rules in cats.values():
        assert len(rules) >= 1
        for rule in rules:
            assert "name" in rule
            assert "description" in rule
            assert "threshold" in rule


# TK-03
def test_load_element_properties():
    data = load_knowledge("element_properties")
    assert "elements" in data
    elements = data["elements"]
    assert len(elements) >= 20
    for elem in elements.values():
        assert "symbol" in elem
        assert "name" in elem
        assert "atomic_number" in elem
        assert "atomic_mass" in elem
        assert "electronegativity" in elem
        assert "covalent_radius" in elem


# TK-04
def test_load_benchmarks():
    data = load_knowledge("benchmarks")
    assert "benchmarks" in data
    benchmarks = data["benchmarks"]
    assert "matbench_discovery" in benchmarks
    assert "matbench_v0_1" in benchmarks
    for bench in benchmarks.values():
        assert "name" in bench
        assert "tasks" in bench
        for task in bench["tasks"]:
            assert "name" in task
            assert "metric" in task


# TK-05
def test_list_knowledge():
    names = list_knowledge()
    assert isinstance(names, list)
    assert "mlip_models" in names
    assert "validation_rules" in names
    assert "element_properties" in names
    assert "benchmarks" in names
