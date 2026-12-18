# Delivery gates

- [x] Inspect checkout, define architecture, API and risks.
- [x] 1. Lock Python 3.12 dependencies. Validate real and malformed CSVs, track versions, report duplicates and prove deterministic disjoint 70/15/15 splits. Run automated checks and report before advancing.
- [x] 2. Generate training EDA, compare seven regressors with fold-local preprocessing and report five-fold MAE, ablations and timing. See [Phase 2 results](docs/phase-2.md).
- [x] 3. Tune with Optuna. Freeze selection before calibration and test evaluation. Measure interval coverage, widths, subgroup errors with and without sex, SHAP additivity and held-out scores. See the [model card](docs/model_card.md).
- [x] 4. Verify FastAPI contracts, privacy, limits, readiness and PostgreSQL migrations with integration tests. See [API verification](docs/api_reference.md).
- [x] 5. Exercise six Next.js pages, responsive themes, keyboard navigation, downloads and failures against the API. See [dashboard verification](docs/phase-5.md).
- [x] 6. Verify MLflow lineage, integrity and promotion gates, aggregate telemetry and synthetic drift detection. See [lifecycle verification](docs/phase-6.md).
- [x] 7. Verify coverage, browser tests, Docker Compose and the [Pages demo](https://legendaryakshat.github.io/InsureIQ-Demo/). GitHub Pages is the zero-cost public deployment. See [release evidence](docs/phase-7.md).
- Optional cloud deployment. Cloud Run, Vercel and managed PostgreSQL were deferred under the zero-cost hosting decision.
- [x] 8. Publish [reproducible results](docs/results.md), [data](data/README.md) and [model](docs/model_card.md) cards, the [screenshot gallery](docs/screenshots/README.md) and [setup guide](README.md).
- [x] Implement the [ADK assistant](assistant/README.md) with synthetic examples and 44 offline evaluation cases.
- [x] Complete the [live Gemini evaluation](assistant/live-results.md). Verified 13 of 29 live requests and 15 of 15 local refusals.
- [x] Add bounded transient retries and quota cooldowns. The [recovery run](assistant/recovery-results.md) verified 15 of 16 previously unsuccessful cases with Flash-Lite.
- [x] Verify the remaining ordered comparison with Flash-Lite after clarifying argument order.
- [ ] Confirm original Flash availability after its quota resets.

- [x] 9. Run XGBoost inference, intervals and feature contributions in the browser. See [parity checks](docs/phase-9.md).

- [x] 10. Refresh the [seven-page dashboard](docs/screenshots/README.md) with compact navigation, responsive forms, metric explanations and accessible motion. Verify at 320, 390, 768 and 1440 pixels.

- [x] 11. Add the [what-if simulator](docs/screenshots/README.md#what-if-simulator), expandable SHAP waterfalls and locally generated PDF prediction reports to the free static demo.

## Dependencies and risks
Dataset access and redistribution terms constrain fixtures. Keep raw records local. Pin the environment to avoid split changes. Sparse groups limit interpretation. Require a baseline comparison and valid calibration before promotion. Cloud credentials and budget approval precede provisioning. Record measured results and outstanding limitations at each gate.
