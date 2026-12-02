"""Checks the gen-owl flags of ``regenerate_owl_schema`` and their effect on the export.

Each flag, and what the export holds without it::

    --no-use-native-uris
        nexus: names in place of each external slot_uri and class_uri, so no link to
        AIRO, DPV, schema.org or DCMI
    --default-permissible-value-type http://www.w3.org/2004/02/skos/core#Concept
        permissible values typed owl:Class
    --skip-vacuous-min-zero-cardinality-axioms
        owl:minCardinality 0 restrictions, which OWL 2 DL forbids on a transitive slot
    --skip-abstract-class-as-unionof-subclasses
        each abstract class a subclass of the union of its is_a children, so dpv:Policy
        is equivalent to its only child, LLMQuestionPolicy

Two layers, both reading the files on disk:

1. The Makefile recipe passes each flag.
2. The committed export shows each flag's effect.

Running ``OwlSchemaGenerator`` inside the test would pass whatever the Makefile says.
"""

import re
from pathlib import Path

import pytest
import rdflib


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parents[2]
_MAKEFILE = _REPO_ROOT / "Makefile"
_OWL_TTL = _REPO_ROOT / "graph_export" / "owl" / "ai-risk-ontology_schema.ttl"

# ---------------------------------------------------------------------------
# URIs asserted below
# ---------------------------------------------------------------------------

_SKOS = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")
_AIRO = rdflib.Namespace("https://w3id.org/airo#")
_NEXUS = rdflib.Namespace("https://w3id.org/ai-atlas-nexus/")

# common.yaml: slot broad_mappings has  slot_uri: skos:broadMatch
_EXTERNAL_SLOT_URI = _SKOS.broadMatch
_NATIVE_SLOT_URI = _NEXUS.broad_mappings

# common.yaml: class License has  class_uri: airo:License
_EXTERNAL_CLASS_URI = _AIRO.License
_NATIVE_CLASS_URI = _NEXUS.License

# eu_ai_act.yaml: EuAiRiskCategory.EXCLUDED has no meaning:, so gen-owl mints a nexus: URI
_MINTED_PERMISSIBLE_VALUE = _NEXUS["EuAiRiskCategory#EXCLUDED"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_recipe(target: str) -> str:
    """Return the recipe body (tab-indented lines) of a Makefile target.

    Scoped to the target so a flag mentioned in an unrelated recipe -- or in the
    ``help`` target's echo lines -- cannot satisfy the assertions.
    """
    recipe, capturing = [], False
    for line in _MAKEFILE.read_text().splitlines():
        if re.match(rf"^{re.escape(target)}\s*:", line):
            capturing = True
            continue
        if capturing:
            if line.startswith("\t"):
                recipe.append(line)
            elif line.strip():  # next target begins
                break
    assert recipe, f"Makefile target {target!r} not found or has an empty recipe"
    return "\n".join(recipe)


@pytest.fixture(scope="module")
def owl_recipe():
    """The ``regenerate_owl_schema`` recipe body."""
    return _make_recipe("regenerate_owl_schema")


@pytest.fixture(scope="module")
def owl_graph():
    """The committed OWL artifact, parsed."""
    assert _OWL_TTL.is_file(), (
        f"{_OWL_TTL} is missing. It is a committed artifact -- regenerate it with "
        "`make regenerate_owl_schema`."
    )
    graph = rdflib.Graph()
    graph.parse(_OWL_TTL, format="ttl")
    return graph


# ---------------------------------------------------------------------------
# Layer 1 -- the build configuration declares the flags
# ---------------------------------------------------------------------------


class TestMakefileDeclaresOwlFlags:
    """The gen-owl invocation carries the non-default flags."""

    def test_declares_no_use_native_uris(self, owl_recipe):
        assert "--no-use-native-uris" in owl_recipe, (
            "regenerate_owl_schema must pass --no-use-native-uris, otherwise gen-owl "
            "emits nexus: native names and every external slot_uri / class_uri "
            "alignment is silently dropped from the published ontology."
        )

    def test_declares_skos_concept_permissible_value_type(self, owl_recipe):
        assert "--default-permissible-value-type" in owl_recipe, (
            "regenerate_owl_schema must pass --default-permissible-value-type."
        )
        assert "http://www.w3.org/2004/02/skos/core#Concept" in owl_recipe, (
            "--default-permissible-value-type must be skos:Concept; gen-owl otherwise "
            "defaults to owl:Class, typing SKOS concepts as OWL classes."
        )

    def test_declares_skip_vacuous_min_zero_cardinality_axioms(self, owl_recipe):
        assert "--skip-vacuous-min-zero-cardinality-axioms" in owl_recipe, (
            "regenerate_owl_schema must pass --skip-vacuous-min-zero-cardinality-axioms, "
            "otherwise a transitive slot gets an owl:minCardinality 0 restriction."
        )

    def test_declares_skip_abstract_class_as_unionof_subclasses(self, owl_recipe):
        assert "--skip-abstract-class-as-unionof-subclasses" in owl_recipe, (
            "regenerate_owl_schema must pass --skip-abstract-class-as-unionof-subclasses, "
            "otherwise an abstract class with one child becomes equivalent to it."
        )


# ---------------------------------------------------------------------------
# Layer 2 -- the published artifact reflects the flags
# ---------------------------------------------------------------------------


class TestOwlArtifactHonoursFlags:
    """The committed .ttl carries the alignments the flags are there to preserve."""

    def test_external_slot_uri_is_the_property_uri(self, owl_graph):
        """--no-use-native-uris, slot half.

        broad_mappings declares slot_uri: skos:broadMatch, so skos:broadMatch -- not
        nexus:broad_mappings -- must be the property in the exported ontology.
        """
        subjects = set(owl_graph.subjects())
        assert _EXTERNAL_SLOT_URI in subjects, (
            f"{_EXTERNAL_SLOT_URI} is absent from the OWL export. The artifact was "
            "generated without --no-use-native-uris; regenerate with "
            "`make regenerate_owl_schema`."
        )
        assert _NATIVE_SLOT_URI not in subjects, (
            f"{_NATIVE_SLOT_URI} appears in the OWL export, so the native slot URI "
            "shadowed the declared slot_uri."
        )

    def test_external_class_uri_is_the_class_uri(self, owl_graph):
        """--no-use-native-uris, class half.

        License declares class_uri: airo:License, so airo:License -- not nexus:License
        -- must be the OWL class.
        """
        subjects = set(owl_graph.subjects())
        assert _EXTERNAL_CLASS_URI in subjects, (
            f"{_EXTERNAL_CLASS_URI} is absent from the OWL export. The artifact was "
            "generated without --no-use-native-uris; regenerate with "
            "`make regenerate_owl_schema`."
        )
        assert _NATIVE_CLASS_URI not in subjects, (
            f"{_NATIVE_CLASS_URI} appears in the OWL export, so the native class URI "
            "shadowed the declared class_uri."
        )

    def test_permissible_values_typed_as_skos_concept(self, owl_graph):
        """--default-permissible-value-type.

        A permissible value is an individual, not a class. gen-owl's default types it
        owl:Class, which is wrong for a SKOS codelist -- adms:status, for instance,
        declares rdfs:range skos:Concept.
        """
        types = set(owl_graph.objects(_MINTED_PERMISSIBLE_VALUE, rdflib.RDF.type))
        found = types or "no rdf:type"
        assert _SKOS.Concept in types, (
            f"{_MINTED_PERMISSIBLE_VALUE} is not typed skos:Concept (got: {found}). "
            "The artifact was generated without --default-permissible-value-type; "
            "regenerate with `make regenerate_owl_schema`."
        )
        assert rdflib.OWL.Class not in types, (
            f"{_MINTED_PERMISSIBLE_VALUE} is typed owl:Class; a permissible value is an "
            "individual, not a class."
        )

    def test_no_min_zero_cardinality_restriction(self, owl_graph):
        """--skip-vacuous-min-zero-cardinality-axioms.

        owl:minCardinality 0 holds for every individual, so it says nothing, and OWL 2 DL
        allows no cardinality restriction on a transitive property.
        """
        zeros = [
            restriction
            for restriction, value in owl_graph.subject_objects(rdflib.OWL.minCardinality)
            if value.toPython() == 0
        ]
        assert not zeros, (
            f"The OWL export holds {len(zeros)} owl:minCardinality 0 restrictions. The "
            "artifact was generated without --skip-vacuous-min-zero-cardinality-axioms; "
            "regenerate with `make regenerate_owl_schema`."
        )

    def test_no_covering_axiom_for_abstract_classes(self, owl_graph):
        """--skip-abstract-class-as-unionof-subclasses.

        The covering axiom makes an abstract class a subclass of the union of its is_a
        children. With one child that is the child itself, and the two are equivalent.
        """
        subclass_of = set(owl_graph.subject_objects(rdflib.RDFS.subClassOf))
        regenerate = (
            "The artifact was generated without "
            "--skip-abstract-class-as-unionof-subclasses; regenerate with "
            "`make regenerate_owl_schema`."
        )
        covered = sorted(
            owl_graph.qname(cls)
            for cls, superclass in subclass_of
            if (superclass, rdflib.OWL.unionOf, None) in owl_graph
        )
        assert not covered, (
            f"The OWL export makes these classes subclasses of a union: {covered}. "
            + regenerate
        )
        equivalent = sorted(
            f"{owl_graph.qname(cls)} = {owl_graph.qname(superclass)}"
            for cls, superclass in subclass_of
            if isinstance(superclass, rdflib.URIRef)
            and cls < superclass
            and (superclass, cls) in subclass_of
        )
        assert not equivalent, (
            f"The OWL export makes these classes subclasses of each other: {equivalent}. "
            + regenerate
        )
