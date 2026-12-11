"""Render aggregate training statistics without exporting individual records."""

from pathlib import Path

import matplotlib
import numpy as np

from ml.training_data import TrainingData, training_data

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter


def report(data: TrainingData, output: Path) -> None:
    frame = data.frame
    costs = frame.charges
    q1, median, q3 = costs.quantile([0.25, 0.5, 0.75])
    fence = 1.5 * (q3 - q1)
    unusual = int(((costs < q1 - fence) | (costs > q3 + fence)).sum())
    output.mkdir(exist_ok=True, parents=True)
    lines = [
        "# Training data exploration",
        "",
        f"Source SHA-256 `{data.dataset_sha256}`",
        "",
        f"Training SHA-256 `{data.train_sha256}`",
        "",
        f"Across {len(frame):,} records, mean charges were ${costs.mean():,.2f} and median charges were ${median:,.2f}. The middle half ran from ${q1:,.2f} to ${q3:,.2f}. Sample skewness was {costs.skew():.2f}.",
        "",
        f"The 1.5 × IQR rule flagged {unusual} records outside ${q1 - fence:,.2f} to ${q3 + fence:,.2f}. All were retained.",
        "",
        "![Training distributions, grouped medians and correlations](training.png)",
        "",
        "## Completeness after validation",
        "",
        "|Field|Missing|",
        "|---|---:|",
    ]
    lines.extend(f"|{key}|{value}|" for key, value in frame.isna().sum().items())
    lines.extend(
        [
            "",
            "## Representation and charges",
            "",
            "|Group|Value|Rows|Share|Median USD|Mean USD|",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for key in ["smoker", "region", "sex", "children"]:
        for label, group in frame.groupby(key):
            lines.append(
                f"|{key}|{label}|{len(group)}|{len(group) / len(frame):.1%}|{group.charges.median():,.2f}|{group.charges.mean():,.2f}|"
            )
    lines.extend(
        [
            "",
            "Group differences describe associations in this sample. They cannot establish causes or predict savings. Numeric correlations are Pearson coefficients. Shading spans the middle 50% within each bin. Age and BMI charts omit bins with fewer than five records.",
        ]
    )
    (output / "exploration.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout="constrained")
    fig.suptitle(
        f"InsureIQ   /   Training sample     ·     {len(frame):,} records",
        fontsize=18,
        fontweight="bold",
    )
    teal = "#087f79"
    hist = axes[0, 0]
    hist.hist(costs, bins=20, color=teal, rwidth=0.92)
    hist.set(title="Charge distribution", ylabel="Records", xlabel="Charges (USD)")
    hist.locator_params(axis="x", nbins=5)
    hist.xaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
    for ax, key, width in [(axes[0, 1], "age", 5), (axes[0, 2], "bmi", 4)]:
        bins = (frame[key] // width) * width
        quantiles = frame.groupby(bins).charges.quantile([0.25, 0.5, 0.75]).unstack()
        quantiles = quantiles.loc[frame.groupby(bins).size() >= 5]
        x = quantiles.index.to_numpy() + width / 2
        ax.fill_between(x, quantiles[0.25], quantiles[0.75], alpha=0.18, color=teal)
        ax.plot(x, quantiles[0.5], marker="o", color=teal)
        ax.set(
            title=f"Median charges by {key.upper() if key == 'bmi' else key}",
            xlabel=f"Midpoint of {width}-unit bins",
        )
    for ax, key in zip(axes[1, :2], ["smoker", "region"], strict=True):
        grouped = frame.groupby(key).charges.median()
        ax.bar(grouped.index, grouped, color=teal, width=0.6)
        ax.set_title(f"Median charges by {key}")
    for ax in [*axes[0, 1:], *axes[1, :2]]:
        ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
        ax.grid(axis="y", alpha=0.15)
    corr = frame.corr(numeric_only=True)
    ax = axes[1, 2]
    ax.imshow(corr, vmin=-1, vmax=1, cmap="BrBG")
    ax.set_xticks(range(len(corr)), corr.columns)
    ax.set_yticks(range(len(corr)), corr.columns)
    ax.set_title("Numeric correlations")
    for (i, j), v in np.ndenumerate(corr.to_numpy()):
        ax.text(
            j,
            i,
            f"{v:.2f}",
            ha="center",
            va="center",
            color="white" if abs(v) > 0.6 else "black",
        )
    fig.savefig(output / "training.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    report(training_data(), Path("docs"))
