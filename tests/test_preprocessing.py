import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from ml.preprocessing import EXTRA, engineer, pipeline


def profiles():
    return pd.DataFrame(
        {
            "age": [30, 60, 18],
            "sex": ["female", "male", "male"],
            "bmi": [25.0, 30.0, 18.5],
            "children": [1, 0, 2],
            "smoker": ["yes", "no", "yes"],
            "region": ["northwest", "southwest", "northwest"],
        }
    )


def test_interactions_and_bands():
    frame = profiles()
    out = engineer(frame, EXTRA)
    assert out.loc[0, list(EXTRA)].tolist() == [
        900,
        625,
        25,
        30,
        750,
        1,
        "30-44",
        "25-30",
    ]
    assert out.loc[1, list(EXTRA)].tolist() == [
        3600,
        900,
        0,
        0,
        1800,
        0,
        "60plus",
        "30plus",
    ]
    assert out.loc[2, "bmi_group"] == "18.5-25"
    assert frame.shape == (3, 6)
    pd.testing.assert_frame_equal(
        engineer(frame.assign(charges=1), ()), frame, check_like=True
    )


def test_fold_statistics_and_unknown_categories():
    frame = profiles()
    model = pipeline(Ridge(), EXTRA).fit(frame.iloc[:2], [100, 200])
    prep = model.named_steps["prepare"]
    assert (
        prep.named_transformers_["numeric"].named_steps["standardscaler"].mean_[0] == 45
    )
    test = frame.iloc[2:].assign(region="unseen", bmi=np.nan, sex=np.nan)
    assert np.isfinite(model.predict(test)).all()
    assert not any("unseen" in name for name in prep.get_feature_names_out())
