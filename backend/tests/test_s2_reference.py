"""S2 PR 9a: the official reference data (HSN/SAC directory, pincode directory)."""

import shutil

import pytest

from app import reference
from app.rules.gstin import STATES_PACK
from tests.rule_helpers import PACKS


@pytest.mark.parametrize("name", [reference.HSN, reference.PINCODES])
def test_each_dataset_says_where_it_came_from_and_matches_its_hash(name):
    manifest, rows = reference.latest(name)
    source = manifest["source"]
    assert source["url"].startswith("https://") and source["fetched_at"]
    assert len(source["sha256"]) == 64 and manifest["rows"] == len(rows)


def test_a_changed_data_file_is_refused(tmp_path):
    shutil.copytree(reference.ROOT / reference.HSN, tmp_path / reference.HSN)
    data = tmp_path / reference.HSN / "v1" / "data.csv.gz"
    data.write_bytes(data.read_bytes() + b"x")
    with pytest.raises(reference.DatasetError):
        reference.latest(reference.HSN, tmp_path)


def test_hsn_description_of_a_code():
    assert "TILES" in reference.hsn_description("6907")
    assert reference.hsn_description("0101").startswith("LIVE HORSES")  # leading zero kept
    assert reference.hsn_description("9954") == "Construction services"  # SAC
    assert reference.hsn_description("0000") is None


@pytest.mark.parametrize(
    ("pincode", "state", "expected"),
    [
        ("635109", "33", True),  # Hosur, Tamil Nadu
        ("635109", "29", False),
        ("560001", "29", True),  # Bengaluru, Karnataka
        ("000000", "29", None),  # not a pincode we know
    ],
)
def test_address_state_against_the_gstin_state(pincode, state, expected):
    assert reference.address_matches_gstin(pincode, state, PACKS) is expected


def test_every_state_in_the_directory_has_a_gst_state_code():
    manifest, rows = reference.latest(reference.PINCODES)
    names = {str(n).upper() for n in PACKS.versions(STATES_PACK)[-1].value["states"].values()}
    unmatched = {r["state"] for r in rows} - names - set(manifest["state_aliases"])
    assert not unmatched
