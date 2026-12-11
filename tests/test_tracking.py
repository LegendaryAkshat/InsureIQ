import json

import pytest

from ml.benchmark import candidates
from ml.tracking import client, record_benchmark, record_bundle, record_search, run


def test_tracking(bundle, tmp_path):
    path = bundle.artifacts.parent / "choice.json"
    rid = record_bundle(bundle.artifacts, path, bundle.metadata_sha256, tmp_path)
    store = client(tmp_path)
    result = store.get_run(rid)
    assert result.info.status == "FINISHED" and result.data.metrics["fit_seconds"] > 0
    assert result.data.params["metadata_sha256"] == bundle.metadata_sha256
    assert len(store.get_metric_history(rid, "fold_mae")) == 5
    assert len(store.list_artifacts(rid, "bundle")) == 6
    assert record_search(path, 2.0, tmp_path) != rid
    fixture = json.loads(path.read_bytes()) | {
        "scores": {"Original": {"Dummy": {"mae": 4}}},
        "folds": 5,
    }
    bench = tmp_path / "benchmark.json"
    bench.write_text(json.dumps(fixture))
    record_benchmark(bench, candidates(), tmp_path)
    with pytest.raises(ValueError, match="Untrusted"):
        record_bundle(bundle.artifacts, path, "0" * 64, tmp_path)
    with pytest.raises(ValueError, match="selection"):
        record_bundle(bundle.artifacts, bench, bundle.metadata_sha256, tmp_path)
    with pytest.raises(RuntimeError), run("failed", {}, {}, tmp_path) as (_, failed):
        raise RuntimeError()
    assert store.get_run(failed).info.status == "FAILED"
