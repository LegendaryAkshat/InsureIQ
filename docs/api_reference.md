# InsureIQ API v1

Run from the repository root with Python 3.12. On a fresh checkout follow the [data and Phase 3 instructions](../README.md) first. The server never trains a model. Raw data is unnecessary once the bundle is built.

## Local setup

Use process environment variables. The optional [.env.example](../.env.example) lists defaults and is not loaded automatically. SQLite is the local default. To use PostgreSQL instead, set INSUREIQ_DATABASE_URL to a SQLAlchemy postgresql+psycopg URL for a dedicated database before migrating. Supply credentials through your environment or secret manager.

The default metadata digest pins the original v1 run. A local rebuild changes metadata, including its Git revision. Only after building the bundle yourself from trusted code and reviewing the source, set its pin in the same PowerShell session.

```powershell
uv sync --locked
$env:INSUREIQ_METADATA_SHA256 = (Get-FileHash artifacts/v1/metadata.json -Algorithm SHA256).Hash.ToLowerInvariant()
uv run --locked python -m alembic upgrade head
uv run --locked python -m alembic check
uv run --locked python -m backend.smoke
uv run --locked uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Never calculate a trust pin from an unknown download. Joblib deserialization can execute code. The service checks the metadata digest, all five file hashes, input schema and a prediction before serving. A missing migration or invalid bundle leaves readiness unavailable. Correct the problem and restart.

Open [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). Try this synthetic example in a second terminal.

```powershell
$api = "http://127.0.0.1:8000/api/v1"
$profile = @{age=35; sex="male"; bmi=27.5; children=1; smoker="no"; region="southwest"}
Invoke-RestMethod "$api/predict" -Method Post -ContentType application/json -Body ($profile | ConvertTo-Json)
```

## Routes

|Method and path|Input and output|
|---|---|
|GET /health|Process liveness|
|GET /ready|Verified model version and database migration check|
|POST /api/v1/predict|One [profile](../ARCHITECTURE.md) returns a USD estimate, nominal interval, model identity, prediction ID, warnings, elapsed inference time and disclaimer|
|POST /api/v1/predict/batch|Object with profiles array returns ordered predictions. The inference time is for the whole batch.|
|POST /api/v1/compare|Object with profile_a and profile_b returns a, b and difference_usd computed as B minus A|
|POST /api/v1/explain|One profile returns prediction, baseline, signed contributions and interpretation. Floating-point reconstruction can differ by a few cents.|
|GET /api/v1/models|Current version, training dataset digest, selection trial and global feature importance|
|GET /api/v1/metrics|Offline held-out metrics for both Phase 3 configurations|
|GET /api/v1/model-card|Version and Markdown model card|
|GET /api/v1/drift|Latest aggregate report for this version. A null window and empty statistics mean no report exists.|
|GET /api/v1/telemetry|Current-worker inference count, approximate p50/p95 milliseconds and cumulative profile summaries in blocks of 20. Input drift requires matching training lineage. See [monitoring boundaries](phase-6.md).|
|GET /api/v1/activity|Recorded inference request counts and total handler milliseconds by UTC day, route and status across the current day and six prior days. Excludes unmatched requests, including middleware rejections.|
|GET /metrics|Prometheus counters and latency histograms. Requires Authorization header with Bearer token matching INSUREIQ_METRICS_TOKEN. Disabled by default.|

POST JSON must have a fixed Content-Length up to 131072 bytes. Unknown fields, nonfinite values and coerced numeric strings are rejected. Application errors return code, message and request_id. Responses include X-Request-ID and Cache-Control no-store. Expect 401 for protected metrics, 411 for streaming bodies, 413 for oversized payloads, 422 for invalid profiles or batches, 429 with Retry-After for throttling and 503 for unavailable inference. CORS preflights are handled separately.

## Operational limits

- Default batch cap is 50, configurable from 1 to 500. The fixed-minute limiter counts 60 requests per client address per worker by default, excluding probes. Counters reset on restart. Configure trusted proxies and shared edge limits before scaling.
- CORS allows localhost port 3000 by default. This does not authenticate callers. Inference is local and unauthenticated. Keep it on loopback until deployment controls are in place.
- Logs contain route templates, response status, duration and generated request IDs. Never put profiles or secrets in URLs. Database tables hold model metadata, offline summaries, daily route/status counts and total duration, and drift summaries. No profile, individual prediction, IP or request ID is stored there. Failed telemetry writes are logged and do not cancel inference.
- The v1 model card and frozen example are specific to this model. Update them with any new model release. No live accuracy or drift claim is made.

## Phase 4 verification

The complete suite passed 72 tests with 97% statement coverage across ml and backend.app. Ruff and strict mypy passed. PostgreSQL 17 and SQLite both passed upgrade, schema comparison, aggregate upsert and rollback checks. To include PostgreSQL in pytest, set INSUREIQ_TEST_DATABASE_URL to a separate empty disposable database. The test downgrades its schema. Otherwise that case skips.

```powershell
uv run --locked pytest -q --cov=ml --cov=backend.app
uv run --locked ruff check backend ml tests
uv run --locked mypy ml backend/app backend/smoke.py
```

The live loopback check used PostgreSQL and the Phase 3 v1 bundle. Readiness returned HTTP 200. Prediction and explanation both returned $6,094.46 with a nominal 90% interval from $1,985.52 to $10,203.39 for the synthetic example.
