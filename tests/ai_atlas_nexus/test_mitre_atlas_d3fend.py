"""MITRE ATLAS mitigations, the D3FEND techniques they map to, and the crosswalk between them."""

# Standard
from pathlib import Path

# Third party
import pytest
from sssom.parsers import parse_sssom_table

# Internal
from ai_atlas_nexus import AIAtlasNexus


_TSV = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "ai_atlas_nexus"
    / "data"
    / "mappings"
    / "mitre_atlas_mitigations_to_d3fend.sssom.tsv"
)


@pytest.fixture(scope="module")
def actions():
    ran = AIAtlasNexus()
    return {a.id: a for a in ran._ontology.actions}


def test_all_44_atlas_mitigations_loaded(actions):
    mitigations = [
        a
        for a in actions.values()
        if a.isDefinedByTaxonomy == "mitre-atlas-mitigations"
    ]
    assert len(mitigations) == 44
    assert {a.id for a in mitigations} == {f"AML.M{n:04d}" for n in range(44)}
    for a in mitigations:
        assert a.name and a.description
        assert a.url == f"https://atlas.mitre.org/mitigations/{a.id}"


def test_every_mitigation_has_one_crosswalk_decision():
    df = parse_sssom_table(_TSV).df
    assert set(df["subject_id"]) == {f"mitre-atlas:AML.M{n:04d}" for n in range(44)}


def test_every_d3fend_object_is_in_the_graph(actions):
    df = parse_sssom_table(_TSV).df
    objects = {o.split(":")[-1] for o in df["object_id"] if o != "sssom:NoTermFound"}
    d3fend = {a.id for a in actions.values() if a.isDefinedByTaxonomy == "mitre-d3fend"}
    assert objects == d3fend
    for technique in objects:
        assert actions[technique].notes[0].startswith("D3FEND id: D3-")


def test_lifted_mapping_is_in_the_graph(actions):
    assert actions["AML.M0032"].narrow_mappings == [
        "ExecutionIsolation",
        "NetworkIsolation",
    ]
    assert actions["ExecutionIsolation"].broad_mappings == ["AML.M0032"]
    assert "SystemCallFiltering" in actions["AML.M0011"].related_mappings
