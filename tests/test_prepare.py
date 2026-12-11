import hashlib
import json
import sys

import pytest

from ml.data_validation import load
from ml.prepare import main, prepare, split


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "input.csv"
    header = "age,sex,bmi,children,smoker,region,charges"
    records = [f"23,male,25,0,no,southwest,{i}" for i in range(100)]
    path.write_text("\n".join([header, *records, records[0]]))
    return path


def test_disjoint_and_complete(source):
    rows = load(source).rows
    parts = split(rows, 42)
    assert {k: len(v) for k, v in parts.items()} == {
        "train": 70,
        "calibration": 15,
        "test": 15,
    }
    assert set().union(*parts.values()) == set(rows)
    assert split(rows, 42) == parts
    assert split(rows, 43) != parts


def test_small_input(source):
    with pytest.raises(ValueError, match="seven"):
        split(load(source).rows[:6], 42)


def test_publish_and_verify(source, tmp_path):
    dest = prepare(source, tmp_path)
    assert prepare(source, tmp_path) == dest
    other = prepare(source, tmp_path / "replica")
    manifest = json.loads((dest / "manifest.json").read_bytes())
    assert manifest["duplicates_removed"] == 1
    assert manifest["dataset_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    for name, info in manifest["files"].items():
        path = dest / name
        assert path.read_bytes() == (other / name).read_bytes()
        assert info["rows"] == len(load(path).rows)
        assert info["sha256"] == load(path).sha256
    (dest / "train.csv").write_text("tampered")
    with pytest.raises(ValueError, match="differs"):
        prepare(source, tmp_path)


def test_cli(source, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(
        sys, "argv", ["prepare", str(source), "--output", str(tmp_path), "--seed", "8"]
    )
    main()
    assert "-8" in capsys.readouterr().out
    source.write_text("invalid")
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
