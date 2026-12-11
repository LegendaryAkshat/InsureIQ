"""Load a pinned bundle once. Never deserialize unchecked disk contents."""

import hashlib
import json
from io import BytesIO
from time import perf_counter
from uuid import uuid4

import joblib
import pandas as pd

from ml.calibrate import bounds
from ml.explain import contributions

from .config import Settings
from .schemas import Explanation, Interval, Model, Prediction, Profile


class Predictor:
    def __init__(self, settings: Settings):
        def checked(name: str, digest: str) -> bytes:
            raw = (settings.artifacts / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Artifact mismatch")
            return raw

        self.metadata = json.loads(checked("metadata.json", settings.metadata_sha256))

        def read(name: str) -> bytes:
            return checked(name, self.metadata["sha256"][name])

        self.model = Model(version=self.metadata["version"])
        if json.loads(read("feature_schema.json"))["inputs"] != list(
            Profile.model_fields
        ):
            raise ValueError("Incompatible schema")
        self.metrics = json.loads(read("metrics.json"))
        self.importance = json.loads(read("explanations.json"))["mean_absolute_usd"]
        cal = json.loads(read("calibration.json"))
        self.radius = float(cal["radius_usd"]["primary"])
        self.nominal = float(cal["nominal"])
        self.pipeline = joblib.load(BytesIO(read("model.joblib")))
        self.predict(
            [
                Profile(
                    age=35,
                    sex="male",
                    bmi=27.5,
                    children=1,
                    smoker="no",
                    region="southwest",
                )
            ]
        )

    def predict(self, profiles: list[Profile]) -> list[Prediction]:
        start = perf_counter()
        frame = pd.DataFrame([p.model_dump() for p in profiles])
        estimates = self.pipeline.predict(frame).astype(float)
        low, high = bounds(estimates, self.radius)
        elapsed = (perf_counter() - start) * 1000
        return [
            Prediction(
                prediction_id=str(uuid4()),
                estimated_charges=round(max(0.0, float(value)), 2),
                prediction_interval=Interval(
                    lower=round(float(lo), 2),
                    upper=round(float(hi), 2),
                    nominal_coverage=self.nominal,
                ),
                model=self.model,
                inference_time_ms=elapsed,
                warnings=["Negative estimate clipped to zero"] if value < 0 else [],
            )
            for value, lo, hi in zip(estimates, low, high, strict=True)
        ]

    def explain(self, profile: Profile) -> Explanation:
        prediction = self.predict([profile])[0]
        parts = (
            contributions(self.pipeline, pd.DataFrame([profile.model_dump()]))
            .iloc[0]
            .to_dict()
        )
        baseline = parts.pop("baseline")
        if prediction.warnings:
            parts["zero_floor"] = -(baseline + sum(parts.values()))
        return Explanation(
            prediction=prediction, baseline=baseline, contributions=parts
        )
