import pandas as pd

from ml.eda import report
from ml.training_data import TrainingData


def test_aggregate_report(tmp_path):
    frame = pd.DataFrame(
        {
            "age": range(20, 30),
            "children": [0, 1] * 5,
            "sex": ["female", "male"] * 5,
            "smoker": ["yes", "no"] * 5,
            "region": ["northwest", "southwest"] * 5,
            "bmi": range(21, 31),
            "charges": [*range(9), 50000],
        }
    )
    report(TrainingData(frame, "source", "train"), tmp_path)
    text = (tmp_path / "exploration.md").read_text(encoding="utf-8")
    assert "flagged 1 " in text and "|smoker|yes|5|50.0%" in text
    assert (tmp_path / "training.png").read_bytes().startswith(b"\x89PNG")
    assert len(frame) == 10
