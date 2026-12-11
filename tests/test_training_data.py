import pytest

from ml.prepare import prepare
from ml.training_data import training_data


def test_only_verified_training_file_needed(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(
        "age,sex,bmi,children,smoker,region,charges\n"
        + "".join(f"30,male,27,1,no,northeast,{i}\n" for i in range(20))
    )
    folder = prepare(source, tmp_path)
    for name in ("test.csv", "calibration.csv"):
        (folder / name).unlink()
    assert training_data(tmp_path).frame.shape == (14, 7)
    with (folder / "train.csv").open("a") as stream:
        stream.write("35,male,23,1,no,northeast,100\n")
    with pytest.raises(ValueError, match="integrity"):
        training_data(tmp_path)


def test_missing_split(tmp_path):
    with pytest.raises(ValueError, match="exactly one"):
        training_data(tmp_path)
