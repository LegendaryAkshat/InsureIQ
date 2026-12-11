# InsureIQ architecture

InsureIQ studies annual US medical charges in USD for educational use. It cannot quote premiums, determine eligibility, underwrite policies or offer medical advice.

## Offline boundary
A local CSV enters a strict schema check. Record its byte checksum, remove repeated exact records before allocation and publish three disjoint partitions with a manifest. Identical rows could represent different people. Without patient identifiers we can only establish row independence. Keep high charges. Restrict exploratory decisions, preprocessing fits, ablation and five-fold selection to training rows. Use calibration rows for absolute residual quantiles and reserve test rows for frozen release reporting.

## Serving boundary
Offline evaluation exports the pipeline, schema, checksums and calibration. FastAPI verifies the pinned bundle once at startup. Next.js reads versioned aggregate reports at build time and calls the [HTTP API](docs/api_reference.md) for inference, readiness, activity and drift. SQLAlchemy and Alembic manage PostgreSQL or SQLite summaries only. Exclude profiles from persistence and logs. Restrict origins, batch size, rate and metrics access. Drift cannot measure accuracy without outcomes.

## Explanation assistant

The [local assistant](assistant/README.md) runs in its own locked Python environment. The public Next.js export reads a fixed catalog of synthetic answers. The optional loopback service accepts a catalog index and sends only the canonical question to Gemini. Google ADK checks the selected tool and arguments. Local evidence supplies the final answer. The service has no database dependency or write tools. The live verification control is disabled in the static build.

## HTTP contract
All application routes below use /api/v1 and JSON. A profile requires integer age 18–64, finite BMI 15.96–53.13, integer children 0–5, sex male/female, smoker yes/no and region northeast/northwest/southeast/southwest. Reject extra fields.

| Method and path | Input | Success payload |
|---|---|---|
| POST /predict | profile | prediction_id, estimated_charges, currency USD, prediction_interval (lower, upper, nominal_coverage), model (name, version), inference_time_ms, warnings, disclaimer |
| POST /predict/batch | profiles array within configured limit | ordered predictions |
| POST /explain | profile | base value, signed feature contributions in USD, prediction |
| POST /compare | profile_a and profile_b | both predictions and B minus A |
| GET /models | none | loaded model metadata |
| GET /metrics | none | offline scores and sample counts |
| GET /model-card | none | intended use, methodology, subgroup evaluation and limits |
| GET /drift | none | aggregate distribution comparisons and window |
| GET /activity | none | daily inference counts and total latency by route and status |
| GET /telemetry | none | worker-local latency, aggregated input and prediction distributions, interval widths and drift |

Unversioned GET /health reports process liveness, GET /ready requires verified artifacts and restricted GET /metrics exposes Prometheus text. Return 200 on success. Errors contain code, message and request_id without input values. Use 422 for invalid input, 429 for throttling and 503 for unavailable models.
