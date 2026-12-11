# Deployment and verification

The [public demo](https://legendaryakshat.github.io/InsureIQ-Demo/) displays four precomputed synthetic examples. No live inference, profile submission or production telemetry is available there. The [Pages repository](https://github.com/LegendaryAkshat/InsureIQ-Demo) contains only compiled output because the private source repository lacks Pages hosting on its current plan.

## Verified results

[Linux CI](https://github.com/LegendaryAkshat/Health-Insurance-Cost-Prediction/actions/runs/48794991029) passed 91 Python tests with 94% statement coverage across ML and API code, eight Chrome tests and a Compose smoke test. The coverage gate is 85%. PostgreSQL starts before Alembic, then the API and dashboard wait for readiness. The smoke test checks the homepage, browser origin, prediction and explanation against the evaluated bundle.

The Linux runner rebuilt the selected configuration from the checksum-verified dataset. Its synthetic estimate was $6,181.21. The reviewed Windows v1 bundle returned $6,094.46. The reason for the difference remains unverified. Treat the refit as disposable integration evidence. Never promote it as the reviewed release. Live browser checks use the corresponding offline evaluation and calibration files. The Pages and Cloud Run checks retain the original v1 amount.

Chrome verified all six hosted routes at 390 px, including an estimate and an equal-profile comparison, without an API call. The demo uses aggregated analytics and a simulated monitoring view.

## Local Compose

Run from the repository root with Docker Compose v2 and the reviewed v1 bundle under artifacts/v1. In PowerShell use a fresh URL-safe database password and retain it securely for the persistent volume.

```powershell
$env:POSTGRES_PASSWORD = [guid]::NewGuid().ToString('N')
$env:INSUREIQ_METADATA_SHA256 = '306a36d9697b25eee224e5e4daefc5574c40ab427899f27469bc0da6f4d8b671'
docker compose build api frontend
docker compose up -d --no-build --wait --wait-timeout 150
python -m deployment.smoke
docker compose down
```

Open http://127.0.0.1:3107 while running. The API binds to loopback port 8107. PostgreSQL has no host port. The model is mounted read-only. Both application images run as unprivileged users. Keep the volume when stopping the stack.

## Refresh Pages

Run `uv run --locked python -m deployment.demo` with the reviewed local bundle. Inspect the diff of frontend/lib/examples.json. From frontend run `npm ci`, set NEXT_PUBLIC_DEMO to 1 for this build, then run `npm run build`, `node prepare-pages.mjs` and `node check-demo.mjs`. Publish only the reviewed out directory including .nojekyll to the demo repository root. Remove superseded output there. Keep its main branch configured for Pages. Set DEMO_URL to the full published URL including the trailing slash and rerun the check. Clear both variables before local live development.

## Zero-cost portfolio release

The [GitHub Pages site](https://legendaryakshat.github.io/InsureIQ-Demo/) is the public deployment for the portfolio. GitHub Pages is available with GitHub Free for the public demo repository. The containerized API and PostgreSQL support live inference locally. See [GitHub Pages availability](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages).

## Optional private cloud release

Cloud Run, Vercel and managed PostgreSQL were deferred under the zero-cost hosting decision. The release workflow remains available for a future approved billing-enabled project. Before manual dispatch, the project owner must approve the region, budget, retention and quotas. Configure billing alerts at 50%, 80% and 100% of the agreed budget. Alerts do not cap charges. Check database, registry, storage, logging and egress costs separately. Enforce an aggregate request quota at the authenticated gateway before accepting external traffic. The worker limit of 60 requests per minute is local to each process.

1. Use an approved project with Cloud Run, Artifact Registry, IAM Credentials, Secret Manager and Cloud Storage enabled. Create the regional Docker repository insureiq. Store only the reviewed v1 serving files under gs://MODEL_BUCKET/MODEL_SHA256/ using the metadata digest as the folder name. Restrict writes and grant the runtime identity object read access.
2. Use an approved managed PostgreSQL endpoint reachable from Cloud Run with TLS verification. Save its postgresql+psycopg URL as a numbered version of the insureiq-db secret. Grant the runtime identity access to that secret. Review migrations and back up the database first.
3. Restrict Workload Identity Federation to this repository, main and the production environment. Grant the deploy identity repository write, Cloud Run deployment, job execution, service invocation and permission to act as the runtime identity. Configure protected approvals where supported. Never upload a service account key.
4. Set production variables GCP_PROJECT, GCP_REGION, WIF_PROVIDER, DEPLOY_ACCOUNT, RUNTIME_ACCOUNT, MODEL_BUCKET, MODEL_SHA256 and DB_SECRET_VERSION. Set APPROVED_RELEASE_SHA only after review. Dispatch Private Cloud Run release from main with the same full commit SHA. Clear the approval variable after release.
5. The workflow requires passing push CI, pins the image digest, executes migrations and deploys a private API with zero minimum and two maximum instances and concurrency eight. Verify authenticated readiness and the v1 prediction. Confirm anonymous access fails. Inspect logs and billing before widening access. On failure route traffic back with `gcloud run services update-traffic insureiq-api --to-revisions PREVIOUS_REVISION=100 --region REGION --project PROJECT`. Review schema compatibility separately. For an initial failure keep access closed.
6. Vercel remains pending an approved authenticated gateway. Use frontend as the project root, include files outside that directory for docs imports, omit NEXT_PUBLIC_DEMO and set NEXT_PUBLIC_API_URL to the gateway. Allow only the deployed origin for browser requests. Keep service credentials server-side. Repeat the browser checks against the deployed stack before signing off.
