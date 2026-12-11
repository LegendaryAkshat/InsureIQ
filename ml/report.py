"""Create aggregate reports from trusted local evaluation outputs."""

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import matplotlib
import pandas as pd
from sklearn.inspection import permutation_importance

from ml.explain import contributions
from ml.training_data import training_data

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def verify(folder: Path) -> dict[str, Any]:
    metadata = dict(json.loads((folder / "metadata.json").read_bytes()))
    for name in (
        "model.joblib",
        "calibration.json",
        "metrics.json",
        "explanations.json",
        "feature_schema.json",
    ):
        if (
            hashlib.sha256((folder / name).read_bytes()).hexdigest()
            != metadata["sha256"][name]
        ):
            raise ValueError(f"Artifact mismatch: {name}")
    return metadata


def publish(folder: Path, docs: Path) -> None:
    meta = verify(folder)
    data = training_data()
    if (
        meta["train_sha256"] != data.train_sha256
        or meta["selection_sha256"]
        != hashlib.sha256((docs / "selection.json").read_bytes()).hexdigest()
    ):
        raise ValueError("Frozen inputs changed")
    model = joblib.load(folder / "model.joblib")
    x = data.frame.drop(columns="charges")
    values = contributions(model, x)
    perm = permutation_importance(
        model,
        x,
        data.frame.charges,
        n_repeats=5,
        random_state=42,
        scoring="neg_mean_absolute_error",
    )
    report = {
        name: json.loads((folder / f"{name}.json").read_bytes())
        for name in (
            "calibration",
            "metrics",
            "explanations",
            "metadata",
            "feature_schema",
        )
    }
    report["training_permutation_mae_increase"] = dict(
        zip(x.columns, perm.importances_mean.tolist(), strict=True)
    )
    (docs / "evaluation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = [
        "# Held-out performance by group",
        "",
        "Bias is prediction minus observed charge. Errors and average interval widths are in USD. Age and BMI bins include their left boundary. Each row describes a subset of the same test sample. Small groups have high sampling uncertainty.",
    ]
    for key, group in report["metrics"].items():
        lines.extend(
            [
                "",
                "## " + key.replace("_", " ").title(),
                "",
                "|Group|Rows|MAE|RMSE|Bias|90th percentile absolute error|Coverage|Width|",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for label, s in group.items():
            lines.append(
                f"|{label}|{s['n']}|{s['mae']:,.2f}|{s['rmse']:,.2f}|{s['bias']:+,.2f}|{s['p90_absolute_error']:,.2f}|{s['coverage']:.1%}|{s['width']:,.2f}|"
            )
    (docs / "subgroups.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), layout="constrained")
    for ax, series, title in [
        (
            axes[0],
            report["explanations"]["mean_absolute_usd"],
            "Test · mean absolute SHAP",
        ),
        (
            axes[1],
            report["training_permutation_mae_increase"],
            "Training · permutation MAE increase",
        ),
    ]:
        s = pd.Series(series).sort_values()
        ax.barh(s.index.str.replace("_", " "), s.values, color="#0b7977")
        ax.set(title=title, xlabel="USD")
    term = "smoker_bmi_interaction" if "smoker_bmi_interaction" in values else "bmi"
    for status, part in x.groupby("smoker"):
        grouped = values.loc[part.index, term].groupby(part.bmi // 5)
        means = grouped.mean()[grouped.size() >= 5]
        axes[2].plot(
            means.index * 5 + 2.5, means, marker="o", label=f"Smoker · {status}"
        )
    axes[2].set(
        title="Training · "
        + ("smoking × BMI" if term != "bmi" else "BMI")
        + " contribution",
        xlabel="BMI bin midpoint",
        ylabel="Mean SHAP (USD)",
    )
    axes[2].legend()
    fig.savefig(docs / "explanations.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    publish(Path("artifacts/v1"), Path("docs"))
