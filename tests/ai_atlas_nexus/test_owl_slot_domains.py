"""Check that holding a slot never makes an OWL reasoner give a record an extra class.

A reasoner gives a record that holds a slot the slot's domain. Through the slot's
inverse it also gives the record the inverse's range, and any range that the value's
class sets on the inverse. Each of these must already be the record's class or one of
its superclasses. The tests check this in the schema and in the committed OWL export.
"""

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
_ANY = rdflib.URIRef("https://w3id.org/linkml/Any")
_SCHEMA_VIEW = SchemaView(str(_SCHEMA))

# LLMIntrinsic carries these two slots, but their inverses imply a different class.
# #341 removes them and tests that.
_INVERSE_SLOTS_OF_341 = {"implementsCapability", "hasCapability"}


def _inverse_slots(schema):
    """Every slot with an inverse, in either direction, that some class carries."""
    names = set()
    for name, slot in schema.all_slots().items():
        if slot.inverse:
            names.update((name, slot.inverse))
    held = {s for c in schema.all_classes() for s in schema.class_slots(c)}
    return sorted((names & held) - _INVERSE_SLOTS_OF_341)


_INVERSE_SLOTS = _inverse_slots(_SCHEMA_VIEW)


@pytest.fixture(scope="module")
def schema():
    return _SCHEMA_VIEW


@pytest.fixture(scope="module")
def owl_graph():
    graph = rdflib.Graph()
    graph.parse(_OWL_TTL, format="ttl")
    return graph


def _is_class(name, schema):
    return name in schema.all_classes() and name != "Any"


def _may_be(value_class, holder, ancestors):
    """Whether a value of value_class may also be an instance of holder."""
    return (
        value_class is None
        or holder in ancestors(value_class)
        or value_class in ancestors(holder)
    )


def _implied_classes(schema, class_name, slot_name):
    """The classes a reasoner may give a class_name record that holds slot_name.

    They are the range of the slot's inverse, and the range that each class the value
    may belong to sets on the inverse.
    """
    slot = schema.get_slot(slot_name)
    inverses = {n for n, s in schema.all_slots().items() if s.inverse == slot_name}
    if slot.inverse:
        inverses.add(slot.inverse)
    value_class = schema.induced_slot(slot_name, class_name).range
    if not _is_class(value_class, schema):
        value_class = None
    ranges = set()
    for inverse in inverses:
        ranges.add(schema.get_slot(inverse).range)
        ranges.update(
            schema.induced_slot(inverse, holder).range
            for holder in schema.all_classes()
            if inverse in schema.class_slots(holder)
            and _may_be(value_class, holder, schema.class_ancestors)
        )
    return {r for r in ranges if _is_class(r, schema)}


def _restricted(owl_graph, prop):
    """Each class restricted on prop, with the classes it limits prop's values to."""
    restricted = {}
    for restriction in owl_graph.subjects(OWL.onProperty, prop):
        for cls in owl_graph.subjects(RDFS.subClassOf, restriction):
            values = restricted.setdefault(cls, set())
            values.update(owl_graph.objects(restriction, OWL.allValuesFrom))
    return restricted


def _superclasses(owl_graph, cls):
    return set(owl_graph.transitive_objects(cls, RDFS.subClassOf))


def test_schema_gives_each_slot_only_to_classes_in_its_domain(schema):
    wrong = {}
    for class_name in schema.all_classes():
        ancestors = set(schema.class_ancestors(class_name))
        for slot_name in schema.class_slots(class_name):
            domain = schema.get_slot(slot_name).domain
            if _is_class(domain, schema) and domain not in ancestors:
                wrong.setdefault(slot_name, []).append(class_name)
    assert not wrong


def test_owl_export_restricts_each_property_only_on_classes_in_its_domain(owl_graph):
    wrong = {}
    for prop, domain in owl_graph.subject_objects(RDFS.domain):
        if domain == _ANY:
            continue
        for cls in _restricted(owl_graph, prop):
            if domain not in _superclasses(owl_graph, cls):
                wrong.setdefault(str(prop), []).append(str(cls))
    assert not wrong


@pytest.mark.parametrize("slot_name", _INVERSE_SLOTS)
def test_schema_gives_the_slot_only_to_classes_its_inverse_implies(slot_name, schema):
    wrong = {}
    for class_name in schema.all_classes():
        if slot_name in schema.class_slots(class_name):
            implied = _implied_classes(schema, class_name, slot_name)
            missing = implied - set(schema.class_ancestors(class_name))
            if missing:
                wrong[class_name] = sorted(missing)
    assert not wrong


@pytest.mark.parametrize("slot_name", _INVERSE_SLOTS)
def test_owl_export_restricts_the_slot_only_on_classes_its_inverse_implies(
    slot_name, schema, owl_graph
):
    def real(term):
        return isinstance(term, rdflib.URIRef) and term != _ANY

    def ancestors(cls):
        return _superclasses(owl_graph, cls)

    prop = rdflib.URIRef(schema.get_uri(slot_name, expand=True))
    inverses = set(owl_graph.objects(prop, OWL.inverseOf))
    inverses.update(owl_graph.subjects(OWL.inverseOf, prop))
    assert inverses
    restricted = _restricted(owl_graph, prop)
    assert restricted
    wrong = {}
    for cls, values in restricted.items():
        value_class = next((v for v in values if real(v)), None)
        implied = set()
        for inverse in inverses:
            implied.update(r for r in owl_graph.objects(inverse, RDFS.range) if real(r))
            for holder, ranges in _restricted(owl_graph, inverse).items():
                if _may_be(value_class, holder, ancestors):
                    implied.update(r for r in ranges if real(r))
        missing = implied - ancestors(cls)
        if missing:
            wrong[str(cls)] = sorted(str(m) for m in missing)
    assert not wrong
