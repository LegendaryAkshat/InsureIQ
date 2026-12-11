"""Synthetic records only."""

import hashlib

import pytest

from ml.data_validation import load

HEADER = "age,sex,bmi,children,smoker,region,charges"
ROW = "18,female,15.96,0,no,northeast,0"


def test_checksum_and_numeric_duplicates(tmp_path):
    source = tmp_path / "input.csv"
    raw = (
        f"{HEADER}\r\n{ROW}\r\n{ROW}.00\r\n64,male,53.13,5,yes,southwest,999999".encode(
            "utf-8-sig"
        )
    )
    source.write_bytes(raw)
    data = load(source)
    assert data.sha256 == hashlib.sha256(raw).hexdigest()
    assert data.duplicates == 1
    assert len(data.rows) == 2
    assert data.rows[-1].charges == 999999


@pytest.mark.parametrize(
    "header", ["", HEADER + ",id", HEADER.replace("sex", "age"), HEADER[:-8]]
)
def test_schema(tmp_path, header):
    source = tmp_path / "input.csv"
    source.write_text(header)
    with pytest.raises(ValueError, match="expected exactly"):
        load(source)


@pytest.mark.parametrize(
    "index,value",
    [
        (0, "17"),
        (0, "18.1"),
        (1, "other"),
        (2, ""),
        (2, "NaN"),
        (2, "54"),
        (3, "6"),
        (3, "1.5"),
        (4, "false"),
        (5, "east"),
        (6, "-1"),
        (6, "inf"),
        (6, "NaN"),
        (6, "0,1"),
    ],
)
def test_invalid_row(tmp_path, index, value):
    fields = ROW.split(",")
    fields[index] = value
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "\n" + ",".join(fields))
    with pytest.raises(ValueError, match="line 2"):
        load(source)


def test_empty(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(HEADER)
    with pytest.raises(ValueError, match="no records"):
        load(source)
