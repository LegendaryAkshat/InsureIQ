"""Compare fixed candidates without touching calibration or test rows."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import ElasticNet, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold
from xgboost import XGBRegressor

from ml.preprocessing import EXTRA, pipeline
from ml.training_data import TrainingData, training_data


def candidates() -> dict[str, object]:
    return {
        "Dummy": DummyRegressor(strategy="median"),
        "Linear": LinearRegression(),
        "Ridge": Ridge(),
        "Elastic Net": ElasticNet(alpha=0.1, max_iter=10000),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, random_state=42, n_jobs=1
        ),
        "XGBoost": XGBRegressor(
            n_estimators=100, max_depth=3, learning_rate=0.05, n_jobs=1, random_state=42
        ),
        "LightGBM": LGBMRegressor(
            n_estimators=100,
            learning_rate=0.05,
            n_jobs=1,
            random_state=42,
            verbosity=-1,
        ),
    }


def evaluate(
    frame: pd.DataFrame, model: object, features: tuple[str, ...]
) -> dict[str, float]:
    x = frame.drop(columns="charges")
    y = frame.charges
    scores = []
    latency = []
    for train, valid in KFold(n_splits=5, shuffle=True, random_state=42).split(x):
        estimator = pipeline(clone(model), features)
        xt, yt = x.iloc[train], y.iloc[train]
        xv, yv = x.iloc[valid], y.iloc[valid]
        start = perf_counter()
        estimator.fit(xt, yt)
        fit = perf_counter() - start
        pred = estimator.predict(xv)
        scores.append(
            [
                mean_absolute_error(yv, pred),
                root_mean_squared_error(yv, pred),
                r2_score(yv, pred),
                fit,
            ]
        )
        for i in range(5):
            row = xv.iloc[[i % len(xv)]]
            start = perf_counter()
            estimator.predict(row)
            latency.append((perf_counter() - start) * 1000)
    mae, rmse, r2, seconds = np.mean(scores, axis=0)
    return {
        "mae": float(mae),
        "sd": float(np.std(np.array(scores)[:, 0], ddof=1)),
        "rmse": float(rmse),
        "r2": float(r2),
        "fit_seconds": float(seconds),
        "p50_ms": float(np.median(latency)),
        "p95_ms": float(np.percentile(latency, 95)),
    }


def benchmark(data: TrainingData, output: Path) -> None:
    models = candidates()
    results = {
        label: {
            name: evaluate(data.frame, model, features)
            for name, model in models.items()
        }
        for label, features in [("Original", ()), ("Expanded", EXTRA)]
    }
    expanded = results["Expanded"]
    leader = min(expanded, key=lambda key: expanded[key]["mae"])
    ablation = {
        feature: evaluate(
            data.frame, models[leader], tuple(x for x in EXTRA if x != feature)
        )
        for feature in EXTRA
    }
    output.mkdir(exist_ok=True, parents=True)
    payload = {
        "dataset_sha256": data.dataset_sha256,
        "train_sha256": data.train_sha256,
        "rows": len(data.frame),
        "seed": 42,
        "folds": 5,
        "scores": results,
        "ablation_model": leader,
        "omissions": ablation,
    }
    (output / "benchmark.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = [
        "# Five-fold benchmark",
        "",
        f"Training rows only · {len(data.frame)} observations · shuffled KFold seed 42",
        "",
        f"Training SHA-256 `{data.train_sha256}`",
        "",
        "Each fold fits its own preprocessing pipeline. Scores and fit times are fold means. SD is the sample standard deviation of fold MAE. Latency includes preprocessing for 25 warm single-row calls per configuration on the local machine. Timing varies with system load.",
        "",
        "|Inputs|Model|MAE USD|SD USD|RMSE USD|R²|Fit s|p50 ms|p95 ms|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, group in results.items():
        for name, s in sorted(group.items(), key=lambda pair: pair[1]["mae"]):
            lines.append(
                f"|{label}|{name}|{s['mae']:,.2f}|{s['sd']:,.2f}|{s['rmse']:,.2f}|{s['r2']:.4f}|{s['fit_seconds']:.3f}|{s['p50_ms']:.2f}|{s['p95_ms']:.2f}|"
            )
    lines.extend(
        [
            "",
            f"## Feature ablation with {leader}",
            "",
            "For the lowest-MAE expanded model, remove one engineered feature at a time. Positive changes mean removal increased error. Correlated features can mask each other. Small differences may reflect fold variability.",
            "",
            "|Removed input|MAE USD|Change USD|",
            "|---|---:|---:|",
        ]
    )
    for key, s in ablation.items():
        lines.append(
            f"|{key}|{s['mae']:,.2f}|{s['mae'] - expanded[leader]['mae']:+,.2f}|"
        )
    lines.extend(
        [
            "",
            "These are exploratory validation scores. Selection on the same folds can make estimates optimistic. Calibration and test evaluation remain pending.",
        ]
    )
    (output / "benchmark_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    from ml.tracking import record_benchmark

    benchmark(training_data(), Path("docs"))
    record_benchmark(Path("docs/benchmark.json"), candidates())
