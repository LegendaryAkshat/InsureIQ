"""Validate a single immutable snapshot of the Medical Cost CSV."""

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import NamedTuple


class Record(NamedTuple):
    age: int
    sex: str
    bmi: float
    children: int
    smoker: str
    region: str
    charges: float


class Dataset(NamedTuple):
    sha256: str
    rows: tuple[Record, ...]
    duplicates: int


def parse(fields: dict[str, str]) -> Record:
    if not all(value.strip() for value in fields.values()):
        raise ValueError("missing value")
    try:
        row = Record(
            int(fields["age"]),
            fields["sex"],
            float(fields["bmi"]),
            int(fields["children"]),
            fields["smoker"],
            fields["region"],
            float(fields["charges"]),
        )
    except ValueError:
        raise ValueError("invalid numeric type") from None
    checks = {
        "age": 18 <= row.age <= 64,
        "sex": row.sex in {"male", "female"},
        "bmi": 15.96 <= row.bmi <= 53.13,
        "children": 0 <= row.children <= 5,
        "smoker": row.smoker in {"yes", "no"},
        "region": row.region in {"northeast", "northwest", "southeast", "southwest"},
        "charges": math.isfinite(row.charges) and row.charges >= 0,
    }
    for key, valid in checks.items():
        if not valid:
            raise ValueError(f"invalid {key}")
    return row


def load(path: Path) -> Dataset:
    raw = path.read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if sorted(header) != sorted(Record._fields):
        raise ValueError("expected exactly " + ", ".join(Record._fields))
    unique: dict[Record, None] = {}
    count = 0
    for values in reader:
        count += 1
        try:
            if len(values) != len(header):
                raise ValueError("wrong column count")
            unique[parse(dict(zip(header, values, strict=True)))] = None
        except ValueError as error:
            raise ValueError(f"line {reader.line_num}: {error}") from None
    if not unique:
        raise ValueError("no records")
    return Dataset(hashlib.sha256(raw).hexdigest(), tuple(unique), count - len(unique))
