"""Export the reviewed v1 trees and check JavaScript against the Python pipeline."""

import json
import subprocess
from pathlib import Path
from random import Random

import pandas as pd

from backend.app.config import Settings
from backend.app.predictor import Predictor
from ml.explain import contributions

TARGET = Path("frontend/lib/browser-model.json")


def export(predictor: Predictor) -> dict[str, object]:
    pipeline = predictor.pipeline
    scaler = pipeline[1].named_transformers_["numeric"][-1]
    model = json.loads(pipeline[-1].get_booster().save_raw(raw_format="json"))[
        "learner"
    ]
    booster = model["gradient_booster"]
    trees = []
    if booster["name"] != "gbtree" or model["objective"]["name"] != "reg:squarederror":
        raise ValueError("Expected the v1 regression trees")
    for tree in booster["model"]["trees"]:
        if any(tree["split_type"]):
            raise ValueError("Unsupported categorical split")
        # A node contains feature, threshold (or leaf output), children and cover.
        trees.append(
            list(
                zip(
                    tree["split_indices"],
                    tree["split_conditions"],
                    tree["left_children"],
                    tree["right_children"],
                    tree["sum_hessian"],
                    strict=True,
                )
            )
        )
    return {
        "version": predictor.model.version,
        "features": model["feature_names"],
        "mean": scaler.mean_.tolist(),
        "scale": scaler.scale_.tolist(),
        "base": json.loads(model["learner_model_param"]["base_score"])[0],
        "radius": predictor.radius,
        "nominal": predictor.nominal,
        "trees": trees,
    }


def verify(predictor: Predictor, data: dict[str, object]) -> None:
    rng = Random(42)
    rows = [
        e["profile"]
        for e in json.loads(Path("frontend/lib/examples.json").read_bytes())
    ]
    for i in range(512):
        rows.append(
            {
                "age": 18 + i % 47,
                "bmi": [15.96, 18.499, 18.5, 24.999, 25, 29.999, 30, 53.13][i % 8]
                if i < 128
                else round(rng.uniform(15.96, 53.13), 3),
                "children": rng.randrange(6),
                "sex": rng.choice(["male", "female"]),
                "region": rng.choice(
                    ["southwest", "northwest", "southeast", "northeast"]
                ),
                "smoker": rng.choice(["yes", "no"]),
            }
        )
    frame = pd.DataFrame(rows)
    estimates = predictor.pipeline.predict(frame).astype(float)
    shap = contributions(predictor.pipeline, frame)
    script = """import { explain } from './frontend/lib/inference.mjs';
    import { readFileSync } from 'node:fs';
    const {model, rows} = JSON.parse(readFileSync(0,'utf8'));
    console.log(JSON.stringify(rows.map(row=>explain(model,row))));"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps({"model": data, "rows": rows}),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    actual = json.loads(result.stdout)
    errors: list[float] = []
    for i, (record, estimate) in enumerate(zip(actual, estimates, strict=True)):
        prediction = record["prediction"]
        interval = prediction["prediction_interval"]
        amounts = [
            prediction["estimated_charges"],
            interval["lower"],
            interval["upper"],
        ]
        expected = [
            round(max(0.0, float(estimate) + offset), 2)
            for offset in (0, -predictor.radius, predictor.radius)
        ]
        if amounts != expected:
            raise ValueError(f"Case {i}: {amounts} != {expected}")
        components = {"baseline": record["baseline"], **record["contributions"]}
        errors.extend(
            abs(components[key] - value) for key, value in shap.iloc[i].items()
        )
    if max(errors) > 0.05:
        raise ValueError(f"Contribution mismatch {max(errors)}")
    print(
        f"{len(rows)} matching predictions and intervals. Maximum SHAP difference {max(errors):.6f} USD."
    )


if __name__ == "__main__":
    service = Predictor(
        Settings(
            artifacts=Path("artifacts/v1"),
            metadata_sha256=Settings.model_fields["metadata_sha256"].default,
        )
    )
    payload = export(service)
    verify(service, payload)
    TARGET.write_text(
        json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n",
        encoding="utf8",
    )
