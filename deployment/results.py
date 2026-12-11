"""Build the release summary using only published aggregate evidence."""

import json
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def render() -> str:
    benchmark, selection, evaluation = [
        json.loads((DOCS / name).read_bytes())
        for name in ("benchmark.json", "selection.json", "evaluation.json")
    ]
    meta = evaluation["metadata"]
    for key in ("dataset_sha256", "train_sha256", "seed"):
        if not benchmark[key] == selection[key] == meta[key]:
            raise ValueError(f"Inconsistent {key}")
    trials = selection["trials"]
    winner = selection["winner"]
    if winner != meta["trial"] or trials[winner]["mae"] != min(
        t["mae"] for t in trials
    ):
        raise ValueError("Review the selected trial")
    scores = benchmark["scores"]
    lines = [
        "# InsureIQ release results",
        "",
        "Regenerate with `uv run --locked python -m deployment.results`. This summary reads the committed aggregate reports without refitting.",
        "",
        "## Training and selection",
        "",
        f"Mean absolute error in USD across {benchmark['folds']} folds on {benchmark['rows']} training rows. Lower is better.",
        "",
        "| Model | Original inputs | Expanded inputs |",
        "|---|---:|---:|",
    ]
    for name, row in sorted(
        scores["Expanded"].items(), key=lambda pair: pair[1]["mae"]
    ):
        lines.append(
            f"| {name} | ${scores['Original'][name]['mae']:,.2f} | ${row['mae']:,.2f} |"
        )
    lines.extend(
        [
            "",
            f"Optuna trial {winner} had the lowest validation MAE of {len(trials)} trials at ${trials[winner]['mae']:,.2f}. The search reused the training folds. See the [benchmark](benchmark_report.md) and [selection record](selection.json).",
            "",
            "## Frozen test results",
            "",
            f"Separate calibration used {evaluation['calibration']['n']} rows for nominal {evaluation['calibration']['nominal']:.0%} intervals. Coverage measures how often the observed charge fell inside the interval.",
            "",
            "| Model | MAE | RMSE | R² | Covered | Mean width |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for key, label in [("primary", "Primary"), ("without_sex", "Without recorded sex")]:
        m = evaluation["metrics"][key]["all"]
        hits = round(m["coverage"] * m["n"])
        lines.append(
            f"| {label} | ${m['mae']:,.2f} | ${m['rmse']:,.2f} | {m['r2']:.4f} | {hits}/{m['n']} ({m['coverage']:.2%}) | ${m['width']:,.2f} |"
        )
    lines.extend(
        [
            "",
            "The sensitivity comparison cannot establish fairness. Wide intervals limit individual use. See the [model card](model_card.md), [subgroups](subgroups.md) and [evaluation](evaluation.json).",
            "",
            "## Provenance",
            "",
            f"- Model {meta['version']} evaluated at revision `{meta['commit']}`",
            f"- Dataset SHA-256 `{meta['dataset_sha256']}`",
            f"- Training SHA-256 `{meta['train_sha256']}`",
            f"- Split seed {meta['seed']}",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    (DOCS / "results.md").write_text(render(), encoding="utf-8")
