# Phase 6 · Model lifecycle and monitoring

The versioned v1 evaluation remains frozen. This phase verifies reproducibility and observability without changing model selection, retuning on the test sample or authorizing production deployment.

## Reproduce locally

Run from the repository root after the [training and calibration setup](../README.md) and [trusted model pin setup](api_reference.md). Use the same environment for the API and simulation. The tracking database, registered bundles and models remain under ignored artifacts/mlflow. Keep this folder private. MLflow stores absolute local file URIs.

```powershell
uv sync --locked
$env:MLFLOW_DISABLE_TELEMETRY="true"
uv run --locked python -m alembic upgrade head
uv run --locked python -m ml.replay
$run = uv run --locked python -m ml.tracking
uv run --locked python -m ml.registry $run
uv run --locked python -m ml.simulate
uv run --locked mlflow server --backend-store-uri sqlite:///artifacts/mlflow/tracking.db --host 127.0.0.1 --port 5106 --workers 1 --no-serve-artifacts
```

Open [MLflow](http://127.0.0.1:5106) and select InsureIQ. Keep the server on loopback. Use the [frontend guide](phase-5.md) to open Monitoring. The synthetic command appends a labelled database report and regenerates [drift.json](drift.json). Restart the API and rebuild the frontend after changing the reference.

## Tracking and promotion

- Benchmark commands record candidate parameters, fold-mean errors, latency and training time. Tuning records the winning parameters, trial history and search duration. Frozen evaluation records the model bundle, calibration, test report, versions, data digests, seed, Git revision and primary fit duration.
- The tracking command imports an existing trusted bundle. The original v1 fit duration was unavailable and was left unset. The training-only replay refits the selected configuration on five folds and checks each fold MAE to one cent before fitting the complete training set. It never opens either holdout.
- Registry admission requires a finished local run, independently pinned metadata, file and selection hashes, matching training lineage, valid schema, matching selected parameters and successful synthetic inference with additive explanations. Fold scores must be finite, internally consistent and at least as good as the best reference. Both feature configurations need valid 90% calibration and complete subgroup evidence. Held-out error values do not rank candidates.
- Registration sets the educational candidate alias on InsureIQ-XGBoost. Repeating it for the same run and source is idempotent. The source is the local bundle directory containing a joblib pipeline and JSON evidence. Use the pinned Predictor loader. This is not a generic MLflow pyfunc package. The alias never changes the running API or its trust pin. Never trust an unknown pickle or derive the trust pin from an unverified download.

## Monitoring boundaries

The dashboard separates persisted seven-day request totals from current-worker telemetry. The latter resets on restart and is not merged across workers. It reports histogram upper bounds for p50 and p95, with millisecond bucket boundaries increasing by a factor of 1.1. Requests above the last boundary can produce an unavailable percentile. The latency measures handler duration, excluding database telemetry writes.

Numeric inputs use fixed bins for population stability index with smoothing. Categorical features use base-two Jensen–Shannon divergence. Only complete blocks of 20 successful profiles contribute to published cumulative summaries. This limits small updates but does not guarantee anonymity. The API retains aggregate counts and interval width totals without storing raw profiles. Protected Prometheus metrics include validation failures, missing-field counts and an interval-width histogram. Neither drift nor prediction volume measures live accuracy.

## Measured results

The replay at commit 77579b0 reproduced all five fold errors and mean MAE of $2,514.48. The local run took 4.48 seconds for cross-validation and 0.74 seconds for the final training fit. Timings depend on machine load. The local registry candidate points to persistent storage. An earlier temporary-path entry was tagged superseded. Registry numbering is independent of the serving version v1.

The synthetic comparison increased ages by ten years up to 64 and set every third smoking status to yes. The reference contained 191 smokers among 935 rows and the shifted sample contained 437. The unchanged control scored zero throughout.

|Feature|Measure|Synthetic result|
|---|---|---:|
|Age|Population stability index|1.5316|
|Age|Exact two-sample Kolmogorov–Smirnov statistic|0.2802|
|Smoking status|Jensen–Shannon divergence in bits|0.0571|
|BMI, dependents, recorded sex, region|Applicable distances|0|

The exact KS statistic uses offline samples. Live telemetry has only binned counts. All distribution comparisons use training references, with no patient-level logs or production outcome labels.

## Verification

The full Python suite passed 90 tests including PostgreSQL, SQLite, lifecycle replay, registration, tamper rejection and aggregate privacy checks. Coverage across ml and backend.app was 1,103 of 1,170 statements (94%). MLflow emitted a SQLAlchemy deprecation warning for its internal noload strategy. The locked versions passed integration testing. All eight Chrome tests passed against a production Next.js build, including responsive layouts, refresh and synthetic feature switching. Ruff, strict mypy and TypeScript checks passed.
