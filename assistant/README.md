# InsureIQ explanation assistant

[Explore the public assistant](https://legendaryakshat.github.io/InsureIQ-Demo/assistant/) or run the local commands below. The public page uses 29 precomputed answers. Its browser never receives a Gemini key. The live integration uses Google ADK 2.16.1 with Gemini and runs locally.

## Ask a question

In PowerShell from the repository root, use Python 3.12 and uv. The assistant has a separate lockfile and reads only committed evidence. The main API, database and trained model are unnecessary for these commands.

```powershell
Set-Location assistant
uv sync --locked
uv run --locked python -m insureiq_agent
uv run --locked python -m insureiq_agent "Compare examples 1 and 2."
uv run --locked python -m insureiq_agent 25
```

The first invocation lists all questions. Use a number or the listed wording. The second compares the $6,094.46 and $9,843.19 examples. The third explains the difference between benchmark and tuned validation MAE.

## Gemini via Google ADK

Use a local GOOGLE_API_KEY environment variable or store it as a single GOOGLE_API_KEY entry in the ignored assistant/.env file. Keep the key out of Git, command arguments and browser settings. Use the Gemini Developer API with access to [Gemini 3.5 Flash](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash). The optional INSUREIQ_GEMINI_MODEL setting selects another accessible Gemini ID. Live calls may incur charges.

```powershell
uv run --locked python -m insureiq_agent 25 --gemini
```

For dashboard use, start a loopback service with a request allowance of your choice from 1 through 30. Each accepted attempt consumes one slot even if the provider fails. Restarting resets the allowance.

```powershell
uv run --locked python -m insureiq_agent.web --serve 5
```

In a second terminal at the repository root, enable the local control before starting Next.js.

```powershell
$env:NEXT_PUBLIC_LOCAL_ASSISTANT = "1"
npm ci --prefix frontend
npm run dev --prefix frontend -- --webpack --hostname 127.0.0.1 --port 3106
```

Open [Assistant](http://127.0.0.1:3106/assistant), select a question and click **Verify with Gemini**. The dashboard shows a verification label only when the returned source, tool and answer match its snapshot. The main API status is independent. The bridge listens on 127.0.0.1 port 8118 and accepts only the local dashboard origin and a question index. Origin checks do not authenticate local processes. Keep the bridge private and stop it after use.

## Evidence and boundaries

Only approved catalog questions reach the provider. The CLI rejects unlisted text before credential lookup. The web route rejects raw prompts and extra keys. The model sees a canonical question and tool descriptions. ADK permits one model turn, compares the proposed function and ordered arguments against the selected question and skips model summarization. The runner checks the result against a second local lookup. All displayed wording and numbers come from deterministic tools. A provider failure cannot become a verified answer.

| Question | Read-only tools | Evidence |
|---|---|---|
| Estimate, drivers and comparisons | get_prediction, explain_prediction, compare_scenarios | [Four synthetic profiles](../frontend/lib/examples.json) |
| Validation | get_validation | [Benchmark](../docs/benchmark.json) and [selection](../docs/selection.json) |
| Test accuracy and intervals | get_model_metrics, explain_interval | [Evaluation](../docs/evaluation.json) |
| Scope and limitations | get_model_limitations | [Model card](../docs/model_card.md) and [data card](../data/README.md) |
| Simulated drift | get_drift | [Drift experiment](../docs/drift.json) |

No free-form personal profiles, insurance decisions, treatment recommendations, live accuracy claims or tools for arbitrary files, web browsing or code execution are supported.

## Evaluation

Run from assistant. The first two commands need no credentials. The last command uses up to 29 live model requests and writes a separate local report under ignored artifacts.

```powershell
uv run --locked pytest -q
uv run --locked python -m insureiq_agent.benchmark
New-Item -ItemType Directory -Force ../artifacts | Out-Null
uv run --locked python -m insureiq_agent.benchmark --gemini | Set-Content -Encoding utf8 ../artifacts/gemini-results.json
```

[Offline results](offline-results.json) scored 44/44. The [fixed cases](insureiq_agent/cases.json) include 29 scripted ADK tool calls and 15 local refusals. Scripted calls supply the expected function and arguments. This measures tool execution, grounding and validation. It cannot measure Gemini's ability to select a tool. The [live run](live-results.md) on December 11, 2026 passed 13 of 29 Gemini requests (44.8%) and 15 of 15 local refusals. Six requests returned HTTP 429, five returned HTTP 503 and five reached the 60-second timeout. All 13 completed calls matched the expected tool, arguments and evidence. The remaining 16 cases provided no verified selection. Validation, test metrics, interval explanation, limitations and drift each had one unsuccessful attempt, so live behavior for those tools remains unverified.

The runner spaces request starts at least 13 seconds apart, disables SDK retries and returns a nonzero exit code if any case fails. Preserve the JSON even on failure. To repeat the evaluation, first check provider availability and quota for the chosen model. Keep each new run separate from the [original records](live-results.json). Run `uv run --locked python -m insureiq_agent.report` to rebuild the committed summary without sending requests.

Negative tests inject an incorrect profile, a different tool, two calls, no call and an invented dollar amount. Wrong or missing calls fail closed. Model prose is discarded. A prompt asking for an insurance decision or requesting a key is refused before any model call. The benchmark retains the case and failure type without recording provider payloads or secrets.

## Rerun failed cases

The [recovery evaluation](recovery-results.md) records the quota-blocked Flash run and 15 of 16 verified Flash-Lite cases.

The recovery runner selects only failed live requests from the original report. It preserves their order and does not send local refusal cases. It waits at least 15 seconds after each attempt, uses a 45-second minimum after HTTP 429 and honors a longer numeric Gemini RetryInfo delay. If the provider requests more than two minutes, it stops making requests and records the remaining cases as unattempted. It tries each eligible case once before using any remaining request budget on transient errors. It never retries a mismatched tool result.

```powershell
uv run --locked python -m insureiq_agent.rerun --max-requests 16 --output ../artifacts/recovery-flash.json
uv run --locked python -m insureiq_agent.rerun --model gemini-3.5-flash-lite --max-requests 19 --output ../artifacts/recovery-flash-lite.json
```

Each command can consume paid quota. Use a new output path and choose one model per run. The first command allows one request per case. The second allows up to three additional transient retries. Flash-Lite is an explicit fallback with its own results. To select it for local assistant use, set INSUREIQ_GEMINI_MODEL to gemini-3.5-flash-lite before starting the CLI or bridge. The public demo is unchanged.

After reviewing changes to the evidence, run `uv run --locked python -m insureiq_agent.web --export` to refresh [the dashboard snapshot](../frontend/lib/answers.json). Review any changed expectations before replacing the recorded report. Follow the [Pages release guide](../docs/phase-7.md) for public updates.
