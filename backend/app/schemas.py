from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Profile(Strict):
    age: int = Field(ge=18, le=64)
    sex: Literal["male", "female"]
    bmi: float = Field(ge=15.96, le=53.13)
    children: int = Field(ge=0, le=5)
    smoker: Literal["yes", "no"]
    region: Literal["northeast", "northwest", "southeast", "southwest"]


class Batch(Strict):
    profiles: list[Profile] = Field(min_length=1, max_length=500)


class Scenarios(Strict):
    profile_a: Profile
    profile_b: Profile


class Model(Strict):
    name: str = "XGBoost"
    version: str


class Interval(Strict):
    lower: float = Field(ge=0)
    upper: float = Field(ge=0)
    nominal_coverage: float = Field(gt=0, lt=1)


class Prediction(Strict):
    prediction_id: str
    estimated_charges: float = Field(ge=0)
    currency: Literal["USD"] = "USD"
    prediction_interval: Interval
    model: Model
    inference_time_ms: float = Field(ge=0)
    warnings: list[str] = []
    disclaimer: str = "Educational medical charge estimate only. Not an insurance quote or medical advice."


class Explanation(Strict):
    prediction: Prediction
    baseline: float
    contributions: dict[str, float]
    interpretation: str = (
        "Signed USD contributions explain model behavior, not causal effects."
    )


class Comparison(Strict):
    a: Prediction
    b: Prediction
    difference_usd: float
