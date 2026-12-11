"""Native XGBoost TreeSHAP in USD, grouped across encoded levels."""

from typing import Any

import numpy as np
import pandas as pd
from xgboost import DMatrix


def contributions(model: Any, x: pd.DataFrame) -> pd.DataFrame:
    transformed = model[:-1].transform(x)
    matrix = DMatrix(transformed, nthread=1)
    raw = model[-1].get_booster().predict(matrix, pred_contribs=True).astype(float)
    result = pd.DataFrame({"baseline": raw[:, -1]}, index=x.index)
    for name, values in zip(transformed.columns, raw[:, :-1].T, strict=True):
        key = name.split("__", 1)[1]
        for prefix in ("region", "sex", "smoker", "age_group", "bmi_group"):
            if name.startswith("categorical__" + prefix + "_"):
                key = prefix
                break
        result[key] = result.get(key, 0.0) + values
    np.testing.assert_allclose(result.sum(axis=1), model.predict(x), atol=0.1, rtol=0)
    return result


def explain(model: Any, x: pd.DataFrame) -> dict[str, Any]:
    values = contributions(model, x)
    residual = values.sum(axis=1) - model.predict(x)
    profile = {
        "age": 35,
        "sex": "male",
        "bmi": 27.5,
        "children": 1,
        "smoker": "no",
        "region": "southwest",
    }
    example = pd.DataFrame([profile])
    local = contributions(model, example).iloc[0].to_dict()
    return {
        "method": "XGBoost native TreeSHAP",
        "max_additivity_error_usd": float(abs(residual).max()),
        "mean_absolute_usd": values.drop(columns="baseline")
        .abs()
        .mean()
        .sort_values(ascending=False)
        .to_dict(),
        "synthetic_example": {
            "profile": profile,
            "prediction": float(model.predict(example)[0]),
            "components": local,
        },
    }
