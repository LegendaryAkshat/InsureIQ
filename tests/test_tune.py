import pytest

from ml.training_data import TrainingData
from ml.tune import build, search
from tests.test_benchmark import sample


def test_search_and_sex_exclusion():
    data = TrainingData(sample(), "source", "train")
    with pytest.raises(ValueError):
        search(data, 1)
    result = search(data, 2)
    assert result["train_sha256"] == "train"
    assert result["winner"] == min(range(2), key=lambda i: result["trials"][i]["mae"])
    for trial in result["trials"]:
        assert len(trial["fold_mae"]) == 5
        model = build(trial["params"], include_sex=False).fit(
            data.frame.drop(columns="charges"), data.frame.charges
        )
        assert not any(
            "sex" in key for key in model.named_steps["prepare"].get_feature_names_out()
        )
