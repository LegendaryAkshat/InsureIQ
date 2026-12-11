# InsureIQ

Explainable Health Insurance Cost Prediction

**Phase 6 adds local MLflow tracking, candidate verification and drift monitoring.** Explore US medical charges with hypothetical profiles. The estimates cannot provide insurance quotes, medical advice or eligibility decisions.

[Run the lifecycle checks](docs/phase-6.md) · [Synthetic drift results](docs/drift.json)

[Start the dashboard](docs/phase-5.md) · [Mobile prediction example](docs/screenshots/prediction-mobile.png) · [API reference](docs/api_reference.md)

![InsureIQ overview with held-out metrics, training charges and SHAP contributions](docs/screenshots/overview.png)

The [model card](docs/model_card.md) reports $2,629.69 test MAE and 181 of 201 observations inside the nominal 90% prediction intervals. Review [subgroup limitations](docs/subgroups.md) before interpreting these results.

[Architecture and API contracts](ARCHITECTURE.md) · [Roadmap](IMPLEMENTATION_PLAN.md) · [Phase 1 report](docs/phase-1.md)

## Quick start

From the repository root in PowerShell with Python 3.12 and uv installed, run the following once. Skip the download and extraction if you already have the [Kaggle dataset](https://www.kaggle.com/datasets/mirichoi0218/insurance) at data/raw/insurance.csv.

```powershell
uv sync --locked
curl.exe -fsSL https://www.kaggle.com/api/v1/datasets/download/mirichoi0218/insurance -o data/raw/insurance.zip
Expand-Archive data/raw/insurance.zip data/raw
uv run --locked python -m ml.prepare
```

The command prints the local output directory. Its manifest records the input SHA-256, seed, duplicate count and each output checksum. Run again to verify existing files. Use a separate output directory to investigate a mismatch. A custom invocation looks like `uv run python -m ml.prepare path/to/insurance.csv --seed 42 --output data/splits`.

## Reproduce Phase 2

Read the [Phase 2 findings](docs/phase-2.md) for the validation results and limitations.

After preparation, run these commands from the same checkout with exactly one seed-42 split directory under data/splits.

```powershell
uv run --locked python -m ml.eda
uv run --locked python -m ml.benchmark
```

Both commands verify the training checksum and row count. They regenerate the [exploration report](docs/exploration.md), [benchmark tables](docs/benchmark_report.md) and [numeric results](docs/benchmark.json). The benchmark fits 110 pipelines across 22 configurations. It does not export a serving model or read calibration or test files.

The original inputs are age, sex, BMI, children, smoking status and region. Expanded pipelines add squared age and BMI, smoking interactions with age and BMI, age times BMI, a dependents indicator and two categorical bands. Age bands start at 30, 45 and 60 above the youngest group. BMI bands start at 18.5, 25 and 30 above the lowest group. Each lower boundary is inclusive.

Every fit learns median imputation and scaling for numeric columns and most-frequent imputation and one-hot encoding for categories from its own training fold. Unknown categories map to zero indicators. The dummy baseline predicts the fold median. Compare configurations by mean validation MAE. Treat timing as local measurements and reserve held-out evaluation for Phase 3.

## Reproduce Phase 3

After the initial data preparation, use the committed [frozen selection](docs/selection.json) to rebuild the local model and regenerate the reports.

```powershell
uv run --locked python -m ml.evaluate
uv run --locked python -m ml.report
```

Evaluation writes the primary pipeline, calibration, schema, metrics, explanations and checksums under artifacts/v1. Reporting verifies the local bundle before loading it. Only use trusted local outputs. The reports include the current Git revision, so metadata can change between replays.

To reproduce the training-only 30-trial search separately, run `uv run --locked python -m ml.tune` in a separate checkout with prepared data. It rewrites docs/selection.json. Compare against the frozen selection before replay. The test set has now been evaluated and must stay out of tuning.

## Verification

```powershell
uv run --locked pytest -q --cov=ml --cov=backend.app --cov-report=term-missing
uv run --locked ruff check ml backend tests
uv run --locked mypy ml backend/app backend/smoke.py
```

Tests use synthetic fixtures. Keep raw and derived records out of Git. See the [data card](data/README.md) for accepted fields and limitations.

## Deployment

Explore the [precomputed demo](https://legendaryakshat.github.io/InsureIQ-Demo/) with four synthetic profiles. See the [deployment guide](docs/phase-7.md) for Docker Compose, test evidence and the staged cloud release.

## License

MIT for original code. Dataset terms are separate.
