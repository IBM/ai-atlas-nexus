"""The SKOS mapping slots are symmetric, inverse or transitive, as the SKOS Reference states
(S43 to S45), and the committed OWL export says so."""

# Standard
from pathlib import Path

# Third party
import pytest
import rdflib
from linkml_runtime import SchemaView


_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCHEMA = (
    _REPO_ROOT / "src" / "ai_atlas_nexus" / "ai_risk_ontology" / "schema" / "common.yaml"
)
_OWL_TTL = _REPO_ROOT / "graph_export" / "owl" / "ai-risk-ontology_schema.ttl"
_SKOS = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")

_SYMMETRIC = {
    "close_mappings": _SKOS.closeMatch,
    "exact_mappings": _SKOS.exactMatch,
    "related_mappings": _SKOS.relatedMatch,
}

_INVERSE = {
    "broad_mappings": ("narrow_mappings", _SKOS.broadMatch, _SKOS.narrowMatch),
    "narrow_mappings": ("broad_mappings", _SKOS.narrowMatch, _SKOS.broadMatch),
}

_CARDINALITIES = (
    rdflib.OWL.cardinality,
    rdflib.OWL.minCardinality,
    rdflib.OWL.maxCardinality,
    rdflib.OWL.qualifiedCardinality,
    rdflib.OWL.minQualifiedCardinality,
    rdflib.OWL.maxQualifiedCardinality,
)


@pytest.fixture(scope="module")
def schema():
    return SchemaView(str(_SCHEMA))


@pytest.fixture(scope="module")
def owl_graph():
    graph = rdflib.Graph()
    graph.parse(_OWL_TTL, format="ttl")
    return graph


@pytest.mark.parametrize("slot_name", sorted(_SYMMETRIC))
def test_mapping_slot_is_symmetric(slot_name, schema, owl_graph):
    assert schema.get_slot(slot_name).symmetric
    assert (_SYMMETRIC[slot_name], rdflib.RDF.type, rdflib.OWL.SymmetricProperty) in owl_graph


@pytest.mark.parametrize("slot_name", sorted(_INVERSE))
def test_mapping_slot_declares_its_inverse(slot_name, schema, owl_graph):
    inverse_name, predicate, inverse_predicate = _INVERSE[slot_name]
    assert schema.get_slot(slot_name).inverse == inverse_name
    assert (predicate, rdflib.OWL.inverseOf, inverse_predicate) in owl_graph


def test_exact_mappings_is_transitive(schema, owl_graph):
    assert schema.get_slot("exact_mappings").transitive
    assert (_SKOS.exactMatch, rdflib.RDF.type, rdflib.OWL.TransitiveProperty) in owl_graph


def test_no_cardinality_restriction_on_a_transitive_property(owl_graph):
    """OWL 2 DL allows cardinality restrictions only on simple properties."""
    transitive = set(owl_graph.subjects(rdflib.RDF.type, rdflib.OWL.TransitiveProperty))
    restricted = {
        owl_graph.value(restriction, rdflib.OWL.onProperty)
        for cardinality in _CARDINALITIES
        for restriction in owl_graph.subjects(cardinality)
    }
    assert not transitive & restricted
