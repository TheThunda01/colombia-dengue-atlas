"""Every checksum should identify exactly what a reader can download."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_published_build_receipt():
    receipt = json.loads((ROOT / "reports/build_validation.json").read_bytes())
    processed = ROOT / "data/processed"
    published = ROOT / "site/data"
    names = {"departments.geojson", "map_comparison.csv", "population.csv",
             "surveillance_audit.json", "surveillance_weekly.csv", "surveillance_weekly.json"}
    assert set(receipt["inputs"]) == names
    for name in names:
        content = (processed / name).read_bytes()
        assert b"\r" not in content, name
        assert hashlib.sha256(content).hexdigest() == receipt["inputs"][name], name
        if name != "surveillance_weekly.json":
            assert (published / name).read_bytes() == content, name
    atlas = (published / "atlas.json").read_bytes()
    assert len(atlas) == receipt["atlas_bytes"]
    assert hashlib.sha256(atlas).hexdigest() == receipt["browser_data_sha256"]
    assert json.loads(atlas)["rows"] == json.loads((processed / "surveillance_weekly.json").read_bytes())
