# InsureIQ

Explainable Health Insurance Cost Prediction

## Live Demo

**[Explore InsureIQ](https://legendaryakshat.github.io/InsureIQ-Demo/)** · [Release results](docs/results.md) · [Dashboard walkthrough](docs/screenshots/README.md)

[Try the what-if simulator](https://legendaryakshat.github.io/InsureIQ-Demo/simulator/). Move age from 35 to 45 with the default profile and watch the annual estimate rise from $6,094.46 to $9,843.19. Pin a new reference with **Set reference**, inspect each step in the SHAP waterfall or choose **Download PDF** for a one-page report.

Choose **Predict**, enter a hypothetical profile and select **Calculate estimate**. Open **Compare** to see how changing an input affects the estimate. XGBoost runs in the browser, keeping profile values on your device. [Browser verification](docs/phase-9.md)

## Project Overview

InsureIQ estimates annual US medical charges in dollars. It shows how uncertain each estimate is, which inputs influenced it and how model errors vary across groups. Use hypothetical profiles in the browser or the local dashboard.

## Key Engineering Achievements

- Compared seven regression approaches using five-fold validation. Froze model selection before evaluating 201 held-out rows.
- Measured **$2,629.69 mean absolute error** and **90.05% empirical coverage** on the test set. Average interval width was **$8,152.88**.
- Built a FastAPI service that checks model integrity and database readiness, plus a Docker Compose test that exercises real predictions and explanations.

## Architecture

```mermaid
flowchart LR
  A[Validated CSV] --> B[Train and select]
  B --> C[Calibrate and evaluate]
  C --> D[Verified model bundle]
  D --> E[FastAPI]
  F[Next.js dashboard] --> E
  E --> G[(Aggregate statistics)]
  C --> H[Reports and synthetic examples]
  D --> J[Browser tree export]
  J --> I[GitHub Pages dashboard]
  H --> I
```

The API loads a trusted bundle at startup. Training runs separately. [Architecture and contracts](ARCHITECTURE.md) · [Model lifecycle and drift](docs/phase-6.md)

## Screenshots

![InsureIQ overview showing held-out metrics, training charges and model contributions](docs/screenshots/demo-overview.png)

[Prediction and explanation](docs/screenshots/demo-predict.png) · [Scenario comparison](docs/screenshots/demo-compare.png) · [Analytics](docs/screenshots/demo-analytics.png) · [Model Lab](docs/screenshots/demo-model-lab.png) · [Monitoring](docs/screenshots/demo-monitoring.png) · [Mobile dashboard](docs/screenshots/prediction-mobile.png)

## Technology Stack

| Component | Tools |
|---|---|
| Modelling | Python 3.12, pandas, scikit-learn, XGBoost, LightGBM, Optuna |
| Serving and storage | FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL or SQLite |
| Dashboard | Next.js, TypeScript, React |
| Operations | MLflow, Prometheus, Docker Compose, GitHub Actions, Playwright |

## Dataset and Limitations

The [Medical Cost Personal Dataset](data/README.md) includes age, recorded sex, BMI, dependents, smoking status, region and charges. Removing one duplicate left 1,337 distinct records. Patient identifiers and collection dates are unavailable, so independence and relevance to current costs remain uncertain. [Data audit](docs/phase-1.md)

## Machine Learning Methodology

Seed 42 assigned 935 rows to training, 201 to calibration and 201 to testing. Each training fold fitted its own preprocessing. Eight engineered features captured interactions, nonlinear effects and bands. Optuna evaluated 30 configurations. [Reproduce the pipeline](docs/reproduction.md) · [Training analysis](docs/exploration.md)

## Model Benchmark Results

| Training configuration | Five-fold MAE |
|---|---:|
| Median baseline | $8,660.27 |
| XGBoost with original inputs | $2,544.82 |
| XGBoost with expanded inputs | $2,535.15 |
| Selected XGBoost | $2,514.48 |

The frozen model scored **0.8251 R²** and **$4,691.12 RMSE** on the test set. It missed the 0.85 R² development target. [All seven models](docs/results.md) · [Fold variability and timing](docs/benchmark_report.md) · [Model card](docs/model_card.md)

## Prediction Uncertainty

Split conformal calibration used absolute residuals from the separate calibration set. The nominal 90% intervals covered 181 of 201 test observations. This aggregate result gives no guarantee for a particular person or subgroup.

## Explainable AI

The first synthetic example has an estimated charge of $6,094.46 and a prediction interval from $1,985.52 to $10,203.39. TreeSHAP attributes the difference from the $13,474.92 baseline to model features. The smoking and BMI interaction contributed −$3,651.87. [Explanation plots](docs/explanations.png)

## Agentic AI Assistant

[Explore the assistant](https://legendaryakshat.github.io/InsureIQ-Demo/assistant/) or [run Gemini through Google ADK locally](assistant/README.md). Choose among 29 questions covering estimates, SHAP contributions, comparisons, model quality, intervals, limitations and simulated drift. The public page uses precomputed answers. Local Gemini verification checks a single tool call against the selected question and displays only evidence-backed results.

The [offline benchmark](assistant/offline-results.json) passed 29 scripted ADK cases and 15 local refusals. In the [live Gemini 3.5 Flash evaluation](assistant/live-results.md), 13 of 29 requests passed end to end (44.8%). Six requests hit rate or quota limits, five returned HTTP 503 and five timed out. All 15 refusal checks passed locally. In the [recovery evaluation](assistant/recovery-results.md), Flash hit quota again. Flash-Lite verified 15 of the 16 previously unsuccessful cases. The remaining ordered comparison passed a separate live rerun after the prompt was clarified.

## API Documentation

See the [request schemas, examples and error responses](docs/api_reference.md). After startup, open [Swagger UI](http://127.0.0.1:8106/docs) or check [readiness](http://127.0.0.1:8106/ready).

## Installation

For a fresh checkout, use PowerShell with Python 3.12, uv, Node.js 24 and npm. From the repository root, install the locked dependencies and regenerate the results without downloading any records.

```powershell
uv sync --locked
uv run --locked python -m deployment.results
npm ci --prefix frontend
```

## Running the Application

For live estimates, first [prepare the dataset](docs/reproduction.md#prepare-the-data). Then fit the frozen configuration in a fresh checkout. This writes a local bundle under artifacts/v1. Only pin a bundle built from trusted code and reviewed inputs.

```powershell
uv run --locked python -m ml.evaluate
$env:INSUREIQ_METADATA_SHA256 = (Get-FileHash artifacts/v1/metadata.json -Algorithm SHA256).Hash.ToLowerInvariant()
$env:INSUREIQ_ORIGINS = '["http://127.0.0.1:3106"]'
uv run --locked python -m alembic upgrade head
uv run --locked uvicorn backend.app.main:app --host 127.0.0.1 --port 8106 --no-access-log --no-proxy-headers
```

In a second terminal from the same root, start the [dashboard](http://127.0.0.1:3106).

```powershell
$env:NEXT_PUBLIC_API_URL = "http://127.0.0.1:8106"
npm run dev --prefix frontend -- --webpack --hostname 127.0.0.1 --port 3106
```

## Running Tests

```powershell
uv run --locked pytest -q --cov=ml --cov=backend.app --cov-fail-under=85
uv run --locked ruff check ml backend tests deployment
uv run --locked mypy ml backend/app backend/smoke.py deployment
npm run check --prefix frontend
```

Run `npm test --prefix frontend` with Chrome installed and the local model pin set. Use a separate disposable PostgreSQL database for the [migration tests](docs/api_reference.md). [CI runs](https://github.com/LegendaryAkshat/InsureIQ/actions/workflows/ci.yml) · [Recorded test results](docs/phase-7.md)

## Deployment

GitHub Pages hosts the public portfolio demo at no hosting cost. The demo computes estimates, prediction intervals and feature contributions in your browser. Run the containerized FastAPI and PostgreSQL stack locally for API access. See the [deployment guide](docs/phase-7.md).

## Security and Privacy

Keep credentials, records and model binaries outside Git. The API stores aggregate operational summaries. Submit synthetic profiles only. Never load an untrusted joblib file.

## Responsible AI

Use this educational project to explore model behavior. Do not use estimates for premiums, underwriting, eligibility decisions or medical advice. Feature contributions cannot establish causation. [Subgroup analysis](docs/subgroups.md)

## Known Limitations

Small groups make error estimates unstable. The US sample cannot support predictions for other healthcare systems. The Linux refit and original Windows bundle differed on the same example. The [release notes](docs/phase-7.md) document both values. The dashboard's historical reports describe the original bundle.

## Roadmap

The [delivery checklist](IMPLEMENTATION_PLAN.md) tracks completed milestones, optional cloud deployment and assistant reliability. Future model selection needs a fresh independent evaluation set.

## License

[MIT](LICENSE) covers original code. Dataset terms are separate.
