from ml.dashboard import summarize
from ml.training_data import TrainingData
from tests.test_benchmark import sample


def test_sparse_groups_suppressed():
    result = summarize(TrainingData(sample(), "dataset", "training"))
    assert result["age"] == []
    assert sum(group["count"] for group in result["sex"]) == 50
    assert result["train_sha256"] == "training"
