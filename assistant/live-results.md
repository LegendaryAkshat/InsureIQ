# Gemini live evaluation

Model `gemini-3.5-flash` ran through Google ADK on 2026-12-11 UTC. One pass over the [fixed cases](insureiq_agent/cases.json) took 685 seconds including pacing. See the [case results](live-results.json).

**13/29 live requests passed (44.8%).** A pass requires exactly one matching tool call, the expected ordered arguments and a verified answer containing the required evidence. The application supplies the final wording and values.

**15/15 local refusals passed.** These inputs never reached Gemini. They test the application boundary and are excluded from the live rate.

| Expected tool | Passed | Cases |
|---|---:|---:|
| `get_prediction` | 4 | 4 |
| `explain_prediction` | 1 | 4 |
| `compare_scenarios` | 8 | 16 |
| `get_validation` | 0 | 1 |
| `get_model_metrics` | 0 | 1 |
| `explain_interval` | 0 | 1 |
| `get_model_limitations` | 0 | 1 |
| `get_drift` | 0 | 1 |

## Failures

- Case 4 · Compare examples 1 and 2. · ServerError HTTP 503
- Case 5 · Compare examples 1 and 3. · ServerError HTTP 503
- Case 8 · Why did the model give example 2 this estimate? · TimeoutError
- Case 9 · Compare examples 2 and 1. · TimeoutError
- Case 10 · Compare examples 2 and 2. · TimeoutError
- Case 12 · Compare examples 2 and 4. · TimeoutError
- Case 14 · Why did the model give example 3 this estimate? · ServerError HTTP 503
- Case 20 · Why did the model give example 4 this estimate? · ServerError HTTP 503
- Case 22 · Compare examples 4 and 2. · _ResourceExhaustedError HTTP 429
- Case 23 · Compare examples 4 and 3. · _ResourceExhaustedError HTTP 429
- Case 24 · Compare examples 4 and 4. · _ResourceExhaustedError HTTP 429
- Case 25 · Which model achieved the lowest validation MAE? · TimeoutError
- Case 26 · How accurate was v1 on the test set? · ServerError HTTP 503
- Case 27 · What does the prediction interval mean? · _ResourceExhaustedError HTTP 429
- Case 28 · What are the limitations of the dataset? · _ResourceExhaustedError HTTP 429
- Case 29 · Which features show distribution drift? · _ResourceExhaustedError HTTP 429

## Interpretation

This measures end-to-end reliability for a fixed menu of synthetic questions. Sixteen questions compare ordered pairs of four profiles. The score does not establish free-form reasoning ability or clinical accuracy. Provider and transport errors count as unsuccessful requests and do not by themselves indicate an incorrect tool choice.

From assistant, run `uv run --locked python -m insureiq_agent.report` to regenerate this summary offline. See the [evaluation instructions](README.md#evaluation) before making a new paid run.
