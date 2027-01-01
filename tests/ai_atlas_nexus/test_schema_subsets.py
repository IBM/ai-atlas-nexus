"""The summary, core and extended subsets hold what their descriptions in common.yaml say."""

# Standard
from pathlib import Path

# Third party
import pytest
from linkml_runtime import SchemaView

# Local
from ai_atlas_nexus.toolkit.data_utils import load_yamls_to_container


_SCHEMA = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "ai_atlas_nexus"
    / "ai_risk_ontology"
    / "schema"
    / "ai-risk-ontology.yaml"
)
_CLASS_SUBSETS = {"core", "extended"}


@pytest.fixture(scope="module")
def classes():
    return SchemaView(str(_SCHEMA)).all_classes()


def test_every_class_with_records_is_core_or_extended(classes):
    container = load_yamls_to_container(None)
    populated = {
        type(record).__name__
        for collection in type(container).model_fields
        for record in getattr(container, collection) or []
    }
    untagged = sorted(c for c in populated if not _CLASS_SUBSETS & set(classes[c].in_subset))
    assert not untagged, (
        f"{untagged} have records in the packaged data and are in neither subset. Add "
        "in_subset: extended, or core, to each class in its schema module."
    )


def test_no_abstract_class_is_tagged(classes):
    assert not [name for name, cls in classes.items() if cls.abstract and cls.in_subset]


def test_summary_holds_slots_only(classes):
    assert not [name for name, cls in classes.items() if "summary" in cls.in_subset]
