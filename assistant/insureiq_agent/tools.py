"""Read-only tools. Never load a model binary or accept personal attributes."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
EXAMPLES = json.loads((ROOT / "frontend/lib/examples.json").read_bytes())
REPORT = json.loads((DOCS / "evaluation.json").read_bytes())


def _result(example: str) -> dict:
    if example not in ("1", "2", "3", "4"):
        raise ValueError("Select synthetic example 1 through 4.")
    return EXAMPLES[int(example) - 1]["result"]


def get_prediction(example: str) -> dict:
    """Get the precomputed estimate and interval for a synthetic example ID."""
    p = _result(example)["prediction"]
    ci = p["prediction_interval"]
    return {
        "answer": f"Synthetic example {example} has estimated annual charges of ${p['estimated_charges']:,.2f}. The {ci['nominal_coverage']:.0%} prediction interval spans ${ci['lower']:,.2f} to ${ci['upper']:,.2f}.",
        "source": "frontend/lib/examples.json",
    }


def explain_prediction(example: str) -> dict:
    """Explain a synthetic example using the largest signed SHAP contributions."""
    r = _result(example)
    parts = sorted(r["contributions"].items(), key=lambda pair: -abs(pair[1]))
    drivers = ", ".join(
        f"{name.replace('_', ' ')} {value:+,.2f} USD" for name, value in parts[:3]
    )
    return {
        "answer": f"Example {example} starts at a model baseline of ${r['baseline']:,.2f}. The three largest contributions are {drivers}. Including all remaining terms gives ${r['prediction']['estimated_charges']:,.2f}. These associations do not establish causes.",
        "source": "frontend/lib/examples.json",
    }


def compare_scenarios(first: str, second: str) -> dict:
    """Compare two synthetic example IDs in order and show second minus first."""
    a, b = [
        round(_result(i)["prediction"]["estimated_charges"] * 100)
        for i in (first, second)
    ]
    return {
        "answer": f"Example {first} is ${a / 100:,.2f} and example {second} is ${b / 100:,.2f}. The second minus the first is {(b - a) / 100:+,.2f} USD. This comparison cannot establish a causal effect.",
        "source": "frontend/lib/examples.json",
    }


def get_model_metrics() -> dict:
    """Report held-out performance of the frozen v1 model."""
    m = REPORT["metrics"]["primary"]["all"]
    return {
        "answer": f"On {m['n']} held-out rows, v1 had MAE ${m['mae']:,.2f}, RMSE ${m['rmse']:,.2f} and R² {m['r2']:.4f}. MAE is the average absolute dollar error.",
        "source": "docs/evaluation.json",
    }


def get_validation() -> dict:
    """Identify the lowest validation MAE across the benchmark and tuned trials."""
    s = json.loads((DOCS / "selection.json").read_bytes())
    b = json.loads((DOCS / "benchmark.json").read_bytes())
    score = s["trials"][s["winner"]]["mae"]
    best, name, inputs = min(
        (row["mae"], name, inputs)
        for inputs, group in b["scores"].items()
        for name, row in group.items()
    )
    return {
        "answer": f"{name} ({inputs.lower()} inputs) led the benchmark at ${best:,.2f} MAE. Tuned XGBoost trial {s['winner']} achieved ${score:,.2f} on the same training folds. These are validation scores.",
        "source": "docs/results.md",
    }


def explain_interval() -> dict:
    """Explain conformal coverage and uncertainty for the held-out set."""
    m = REPORT["metrics"]["primary"]["all"]
    return {
        "answer": f"Calibration used {REPORT['calibration']['n']} separate records to set the interval radius from absolute errors. The nominal 90% intervals covered {round(m['coverage'] * m['n'])} of {m['n']} test charges ({m['coverage']:.2%}). Coverage across similar cases cannot guarantee an individual outcome.",
        "source": "docs/evaluation.json",
    }


def get_model_limitations() -> dict:
    """Retrieve approved dataset limitations and model use restrictions."""
    text = (DOCS / "model_card.md").read_text(encoding="utf8")
    return {
        "answer": text.split("\n\n")[1].replace(
            "[Medical Cost dataset](../data/README.md)", "Medical Cost dataset"
        )
        + " "
        + next(
            line
            for line in (ROOT / "data/README.md")
            .read_text(encoding="utf8")
            .splitlines()
            if line.startswith("These bounds")
        ),
        "source": "docs/model_card.md",
    }


def get_drift() -> dict:
    """Explain synthetic distribution drift, never current production accuracy."""
    stats = json.loads((DOCS / "drift.json").read_bytes())["statistics"]
    return {
        "answer": f"The simulation shifted age (PSI {stats['age_psi']:.4f}) and smoking status (Jensen-Shannon divergence {stats['smoker_js']:.4f} bits). There is no live accuracy evidence in this simulation.",
        "source": "docs/drift.json",
    }


TOOLS = {
    fn.__name__: fn
    for fn in (
        get_prediction,
        explain_prediction,
        compare_scenarios,
        get_model_metrics,
        get_validation,
        explain_interval,
        get_model_limitations,
        get_drift,
    )
}
