"""A class that carries implementsCapability or hasCapability is what the slot's
inverse makes its subject, in the schema and in the committed OWL export, so an OWL
reasoner gives an instance no class the schema does not."""

# Standard
from pathlib import Path

# Third party
import pytest
import rdflib
from linkml_runtime import SchemaView
from rdflib.namespace import OWL, RDFS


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

# implementedByAdapter is the inverse of implementsCapability, possessedByAi of
# hasCapability.
_SLOTS = ["implementsCapability", "hasCapability"]


@pytest.fixture(scope="module")
def schema():
    return SchemaView(str(_SCHEMA))


@pytest.fixture(scope="module")
def owl_graph():
    graph = rdflib.Graph()
    graph.parse(_OWL_TTL, format="ttl")
    return graph


def _implied_classes(schema, class_name, slot_name):
    """The classes a reasoner gives an instance of class_name with a slot_name value.

    gen-owl declares an inverse from the slot definitions only, gives the inverse its
    range, and turns the range each class gives a slot into an owl:allValuesFrom
    restriction.
    """
    inverses = {
        name for name, slot in schema.all_slots().items() if slot.inverse == slot_name
    }
    if schema.get_slot(slot_name).inverse:
        inverses.add(schema.get_slot(slot_name).inverse)
    value_class = schema.induced_slot(slot_name, class_name).range
    holders = []
    if value_class in schema.all_classes():
        holders = schema.class_ancestors(value_class)
    ranges = set()
    for inverse in inverses:
        ranges.add(schema.get_slot(inverse).range)
        ranges.update(
            schema.induced_slot(inverse, holder).range
            for holder in holders
            if inverse in schema.class_slots(holder)
        )
    return {r for r in ranges if r in schema.all_classes() and r != "Any"}


@pytest.mark.parametrize("slot_name", _SLOTS)
def test_schema_gives_the_slot_only_to_classes_its_inverse_implies(slot_name, schema):
    wrong = {}
    for class_name in schema.all_classes():
        if slot_name in schema.class_slots(class_name):
            implied = _implied_classes(schema, class_name, slot_name)
            missing = implied - set(schema.class_ancestors(class_name))
            if missing:
                wrong[class_name] = sorted(missing)
    assert not wrong


@pytest.mark.parametrize("slot_name", _SLOTS)
def test_owl_export_restricts_the_slot_only_on_classes_its_inverse_implies(
    slot_name, schema, owl_graph
):
    def uri(name):
        return rdflib.URIRef(schema.get_uri(name, expand=True))

    class_names = {uri(name): name for name in schema.all_classes()}
    restricted = {
        cls
        for restriction in owl_graph.subjects(OWL.onProperty, uri(slot_name))
        for cls in owl_graph.subjects(RDFS.subClassOf, restriction)
    }
    assert restricted
    wrong = {}
    for cls in restricted:
        superclasses = set(owl_graph.transitive_objects(cls, RDFS.subClassOf))
        implied = _implied_classes(schema, class_names[cls], slot_name)
        missing = {name for name in implied if uri(name) not in superclasses}
        if missing:
            wrong[class_names[cls]] = sorted(missing)
    assert not wrong
