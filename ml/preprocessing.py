"""Fold-local transformations for baseline and ablation experiments."""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

NUMERIC = ("age", "bmi", "children")
CATEGORICAL = ("sex", "smoker", "region")
EXTRA = (
    "age_squared",
    "bmi_squared",
    "smoker_bmi_interaction",
    "smoker_age_interaction",
    "age_bmi_interaction",
    "has_dependents",
    "age_group",
    "bmi_group",
)


def engineer(frame: pd.DataFrame, features: tuple[str, ...]) -> pd.DataFrame:
    result = frame.loc[:, [*NUMERIC, *CATEGORICAL]].copy()
    if not features:
        return result
    smoker = result.smoker.eq("yes").astype(float).where(result.smoker.notna())
    age, bmi = result.age, result.bmi
    values = {
        "age_squared": age**2,
        "bmi_squared": bmi**2,
        "smoker_bmi_interaction": smoker * bmi,
        "smoker_age_interaction": smoker * age,
        "age_bmi_interaction": age * bmi,
        "has_dependents": result.children.gt(0)
        .astype(float)
        .where(result.children.notna()),
        "age_group": pd.cut(
            age,
            [0, 30, 45, 60, float("inf")],
            right=False,
            labels=["under30", "30-44", "45-59", "60plus"],
        ).astype(object),
        "bmi_group": pd.cut(
            bmi,
            [0, 18.5, 25, 30, float("inf")],
            right=False,
            labels=["under18.5", "18.5-25", "25-30", "30plus"],
        ).astype(object),
    }
    for name in features:
        result[name] = values[name]
    return result


def pipeline(
    model: object, features: tuple[str, ...] = (), *, include_sex: bool = True
) -> Pipeline:
    numeric = [*NUMERIC, *(x for x in features if not x.endswith("_group"))]
    categorical = [*CATEGORICAL, *(x for x in features if x.endswith("_group"))]
    if not include_sex:
        categorical.remove("sex")
    transform = ColumnTransformer(
        [
            (
                "numeric",
                make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                numeric,
            ),
            (
                "categorical",
                make_pipeline(
                    SimpleImputer(strategy="most_frequent"),
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ),
                categorical,
            ),
        ]
    ).set_output(transform="pandas")
    return Pipeline(
        [
            ("features", FunctionTransformer(engineer, kw_args={"features": features})),
            ("prepare", transform),
            ("model", model),
        ]
    )
