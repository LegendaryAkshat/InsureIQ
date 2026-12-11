# InsureIQ

Explainable Health Insurance Cost Prediction

**Phase 1 delivers the offline dataset pipeline.** Model training, inference and the web demo are planned. This educational project concerns US medical charges. It cannot provide insurance quotes, medical advice or eligibility decisions.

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

## Verification

```powershell
uv run --locked pytest -q --cov=ml --cov-report=term-missing
uv run --locked ruff check ml tests
uv run --locked mypy ml
```

Tests use synthetic fixtures. Keep raw and derived records out of Git. See the [data card](data/README.md) for accepted fields and limitations.

## License

MIT for original code. Dataset terms are separate.
