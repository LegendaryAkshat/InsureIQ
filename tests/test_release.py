import hashlib
from zipfile import ZipFile

import pytest

from deployment.prepare_ci import extract


def test_verify_archive(tmp_path):
    path = tmp_path / "source.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("insurance.csv", b"rows")
        archive.writestr("../ignored", b"unexpected")
    assert extract(path, hashlib.sha256(b"rows").hexdigest()) == b"rows"
    with pytest.raises(ValueError, match="checksum"):
        extract(path, "0" * 64)
