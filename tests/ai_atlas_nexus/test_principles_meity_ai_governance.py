"""MeitY India AI Governance Guidelines: the seven sutras as Principles."""

import pytest

from ai_atlas_nexus import AIAtlasNexus


_DOC_ID = "doc-meity-india-ai-governance-guidelines"

_SUTRAS = {
    "principle-in-meity-ai-governance-trust-is-the-foundation": "Trust is the Foundation (Sutra 1)",
    "principle-in-meity-ai-governance-people-first": "People First (Sutra 2)",
    "principle-in-meity-ai-governance-innovation-over-restraint": "Innovation over Restraint (Sutra 3)",
    "principle-in-meity-ai-governance-fairness-and-equity": "Fairness and Equity (Sutra 4)",
    "principle-in-meity-ai-governance-accountability": "Accountability (Sutra 5)",
    "principle-in-meity-ai-governance-understandable-by-design": "Understandable by Design (Sutra 6)",
    "principle-in-meity-ai-governance-safety-resilience-and-sustainability": "Safety, Resilience and Sustainability (Sutra 7)",
}


@pytest.fixture(scope="module")
def ran():
    return AIAtlasNexus()


def _meity_principles(ran):
    return [
        p
        for p in ran.get_principles()
        if p.id.startswith("principle-in-meity-ai-governance-")
    ]


def test_meity_document_loaded(ran):
    document = ran.get_document(id=_DOC_ID)
    assert document is not None
    assert document.hasJurisdiction == ["IN"]
    assert str(document.dateCreated) == "2025-11-05"
    assert (
        document.url
        == "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025115685601.pdf"
    )


def test_all_seven_sutras_loaded(ran):
    principles = _meity_principles(ran)
    assert {p.id: p.name for p in principles} == _SUTRAS


def test_sutras_reference_the_guidelines(ran):
    principles = _meity_principles(ran)
    assert len(principles) == 7
    for principle in principles:
        assert principle.type == "Principle"
        assert principle.hasDocumentation == [_DOC_ID]
        assert principle.description


def test_get_principle_by_id(ran):
    principle = ran.get_principle(id="principle-in-meity-ai-governance-people-first")
    assert principle.name == "People First (Sutra 2)"


def test_rbi_free_ai_sutras_unaffected(ran):
    rbi = [
        p for p in ran.get_principles() if p.id.startswith("principle-in-rbi-free-ai-")
    ]
    assert len(rbi) == 7
