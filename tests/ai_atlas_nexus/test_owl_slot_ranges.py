"""Check that a slot whose values are records is a link in the schema and in the OWL export.

gen-owl writes a slot with no range as a text property, even when classes narrow the slot
to records.
"""

# Standard
from pathlib import Path

# Third party
import pytest
import rdflib
from linkml_runtime import SchemaView
from rdflib.namespace import OWL, RDF, XSD


_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCHEMA = (
    _REPO_ROOT
    / "src"
    / "ai_atlas_nexus"
    / "ai_risk_ontology"
    / "schema"
    / "ai-risk-ontology.yaml"
)
_OWL_TTL = _REPO_ROOT / "graph_export" / "owl" / "ai-risk-ontology_schema.ttl"


@pytest.fixture(scope="module")
def schema():
    return SchemaView(str(_SCHEMA))


@pytest.fixture(scope="module")
def owl_graph():
    graph = rdflib.Graph()
    graph.parse(_OWL_TTL, format="ttl")
    return graph


def test_schema_gives_a_slot_that_holds_records_a_class_as_its_range(schema):
    classes = schema.all_classes()
    wrong = {}
    for class_name in classes:
        for slot_name in schema.class_slots(class_name, attributes=False):
            if schema.get_slot(slot_name).range in classes:
                continue
            if schema.induced_slot(slot_name, class_name).range in classes:
                wrong.setdefault(slot_name, []).append(class_name)
    assert not wrong


def test_owl_export_uses_each_property_for_text_or_for_records(owl_graph):
    classes = set(owl_graph.subjects(RDF.type, OWL.Class))
    wrong = set()
    for restriction, value in owl_graph.subject_objects(OWL.allValuesFrom):
        if value in classes:
            unwanted = OWL.DatatypeProperty
        elif str(value).startswith(str(XSD)):
            unwanted = OWL.ObjectProperty
        else:
            continue
        prop = owl_graph.value(restriction, OWL.onProperty)
        if (prop, RDF.type, unwanted) in owl_graph:
            wrong.add(str(prop))
    assert not wrong
