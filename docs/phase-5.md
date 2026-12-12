# InsureIQ dashboard

Overview, Predict, Compare, Analytics, Model Lab and Monitoring run locally. The [public demo](https://legendaryakshat.github.io/InsureIQ-Demo/) supports custom hypothetical profiles. See the [dashboard walkthrough](screenshots/README.md). See the [desktop overview](screenshots/overview.png) and [mobile prediction](screenshots/prediction-mobile.png).

## Start in PowerShell

Use Python 3.12, uv, Node.js and npm. This checkout was tested with Node 26.7.0. On a fresh checkout first follow the [data preparation and frozen evaluation steps](../README.md) and [trusted metadata pin instructions](api_reference.md). Keep the pin in the API terminal. Only use trusted model files.

From the repository root, start the API in one terminal.

```powershell
$env:INSUREIQ_ORIGINS='["http://127.0.0.1:3106"]'
uv run --locked python -m alembic upgrade head
uv run --locked uvicorn backend.app.main:app --host 127.0.0.1 --port 8106 --no-access-log --no-proxy-headers
```

Use a second terminal from the repository root.

```powershell
Set-Location frontend
npm ci
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:8106"
.\node_modules\.bin\next.cmd dev --webpack --hostname 127.0.0.1 --port 3106
```

Open [the dashboard](http://127.0.0.1:3106). For a production build run `npm run build` with the same public API URL, then `.\node_modules\.bin\next.cmd start --hostname 127.0.0.1 --port 3106`. No secret belongs in a public frontend variable.

## Data boundaries

- Predict calls the explanation endpoint for one consistent estimate and its signed contributions. Compare calls the paired scenario endpoint. Edits clear old results. Input profiles stay in memory and are omitted from JSON downloads. Use synthetic inputs.
- The overview, training charts and Model Lab use checked-in aggregate snapshots for v1. Rebuild the training summary with `uv run --locked python -m ml.dashboard` from the repository root after preparing the split. Regenerate and review the matching benchmark and evaluation reports before changing model versions.
- Monitoring reads recorded inference calls for seven UTC calendar days and refreshes on demand. It reports mean handler latency from aggregate durations. Missing drift reports stay empty until monitoring experiments supply them. The browser never needs a Prometheus credential.
- Local storage holds the selected appearance. Theme, keyboard skip navigation, chart controls and table views work without storing profiles.

## Verification

Inside frontend run `npm run check` and `npm test` with Chrome installed and the trusted model pin available. Playwright builds a production bundle for ports 3105 and 8105, starts FastAPI with a separate SQLite database, and shuts both test servers down. Rebuild before running a production server with a different API URL.

Eight Chrome tests passed. They exercised all six pages at 1440 and 390 pixels, navigation, theme persistence, chart grouping, feature sets, downloads, model estimates, comparisons, error recovery and monitoring. The synthetic example matched $6,094.46. The Python suite passed 72 tests with 97% statement coverage across ml and backend.app. Its optional PostgreSQL case passed in a separate database run. Ruff, mypy and TypeScript checks passed.
