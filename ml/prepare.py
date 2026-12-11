"""Publish deterministic, content-addressed dataset partitions."""

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory

from ml.data_validation import Record, load


def split(rows: tuple[Record, ...], seed: int) -> dict[str, list[Record]]:
    if len(rows) < 7:
        raise ValueError("need at least seven unique records")
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    holdout = round(len(rows) * 0.15)
    return {
        "train": shuffled[2 * holdout :],
        "calibration": shuffled[:holdout],
        "test": shuffled[holdout : 2 * holdout],
    }


def prepare(source: Path, root: Path, seed: int = 42) -> Path:
    dataset = load(source)
    parts = split(dataset.rows, seed)
    target = root / f"v1-{dataset.sha256}-{seed}"
    root.mkdir(parents=True, exist_ok=True)
    files = {}
    with TemporaryDirectory(dir=root) as temp:
        stage = Path(temp)
        for name, rows in parts.items():
            path = stage / f"{name}.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(Record._fields)
                writer.writerows(rows)
            files[path.name] = {
                "rows": len(rows),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        manifest = {
            "schema_version": 1,
            "dataset_sha256": dataset.sha256,
            "seed": seed,
            "duplicates_removed": dataset.duplicates,
            "unique_rows": len(dataset.rows),
            "files": files,
        }
        (stage / "manifest.json").write_bytes(
            (json.dumps(manifest, indent=2) + "\n").encode()
        )
        if target.exists():
            for item in stage.iterdir():
                if (target / item.name).read_bytes() != item.read_bytes():
                    raise ValueError(f"existing output differs: {item.name}")
        else:
            stage.rename(target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, nargs="?", default=Path("data/raw/insurance.csv")
    )
    parser.add_argument("--output", type=Path, default=Path("data/splits"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        print(prepare(args.source, args.output, args.seed))
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
