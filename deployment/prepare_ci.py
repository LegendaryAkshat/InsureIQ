"""Rebuild the frozen candidate on an ephemeral runner, never on API startup."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from ml.evaluate import evaluate
from ml.prepare import prepare


def extract(archive: Path, expected: str) -> bytes:
    with ZipFile(archive) as source:
        info = source.getinfo("insurance.csv")
        if info.file_size > 1_000_000:
            raise ValueError("Unexpected dataset size")
        raw = source.read(info)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Dataset checksum mismatch")
    return raw


def main() -> None:
    root = Path("artifacts/ci")
    root.mkdir(parents=True, exist_ok=True)
    selection = Path("docs/selection.json")
    raw = root / "insurance.csv"
    raw.write_bytes(
        extract(
            root / "insurance.zip", json.loads(selection.read_bytes())["dataset_sha256"]
        )
    )
    prepare(raw, root)
    folder = root / "v1"
    evaluate(root, selection, folder)
    print(hashlib.sha256((folder / "metadata.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
