"""The lifted mapping files state every SSSOM row, and its inverse where the predicate has one."""

# Standard
from pathlib import Path

# Third party
import pytest
import yaml
from sssom.constants import OBJECT_ID, PREDICATE_ID, SUBJECT_ID
from sssom.parsers import parse_sssom_table

# Internal
from ai_atlas_nexus.toolkit.mapping_utils import drop_no_match_rows


_DATA = Path(__file__).resolve().parents[2] / "src" / "ai_atlas_nexus" / "data"
_TSV_FILES = sorted((_DATA / "mappings").glob("*.tsv"))


@pytest.fixture(scope="module")
def lifter():
    # Importing the lift script loads the whole graph, so do it once.
    from ai_atlas_nexus.ai_risk_ontology.util.lifting import import_entity_mappings

    return import_entity_mappings


def _stated(tsv):
    name = tsv.stem.removesuffix(".sssom") + "_from_tsv_data.yaml"
    lifted = yaml.safe_load((_DATA / "knowledge_graph" / "mappings" / name).read_text())
    return {
        (record["id"], slot, value)
        for records in lifted.values()
        for record in records
        for slot, values in record.items()
        if isinstance(values, list)
        for value in values
    }


@pytest.mark.parametrize("tsv", _TSV_FILES, ids=lambda tsv: tsv.name)
def test_lifted_file_states_every_row_and_its_inverse(lifter, tsv):
    stated = _stated(tsv)
    rows = drop_no_match_rows(parse_sssom_table(tsv)).df
    missing = []
    for subject, predicate, obj in (
        rows[[SUBJECT_ID, PREDICATE_ID, OBJECT_ID]]
        .drop_duplicates()
        .itertuples(index=False)
    ):
        subject, obj = subject.split(":")[-1], obj.split(":")[-1]
        slot = lifter.find_slot_by_curie(predicate)
        if slot and (subject, slot[1], obj) not in stated:
            missing.append(f"{subject} {slot[1]} {obj}")
        inverse = lifter.INVERSE_PREDICATES.get(predicate)
        inverse_slot = lifter.find_slot_by_curie(inverse) if inverse else None
        if inverse_slot and (obj, inverse_slot[1], subject) not in stated:
            missing.append(f"{obj} {inverse_slot[1]} {subject}")
    assert not missing, f"{len(missing)} statements missing, such as {missing[:3]}"
