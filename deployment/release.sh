#!/usr/bin/env bash
set -euo pipefail
host="$REGION-docker.pkg.dev"
image="$host/$PROJECT/insureiq/api:$GITHUB_SHA"
gcloud auth configure-docker "$host" --quiet
docker build -f deployment/Dockerfile.backend -t "$image" .
docker push "$image"
digest=$(docker inspect --format='{{index .RepoDigests 0}}' "$image")
common=(--project="$PROJECT" --region="$REGION" --image="$digest" --service-account="$RUNTIME"
  --set-secrets="INSUREIQ_DATABASE_URL=insureiq-db:$DB_VERSION")
gcloud run jobs deploy insureiq-migrate "${common[@]}" --command=alembic --args=upgrade,head \
  --tasks=1 --max-retries=0 --execute-now --wait
gcloud run deploy insureiq-api "${common[@]}" --no-allow-unauthenticated \
  --min=0 --max=2 --concurrency=8 --memory=1Gi --cpu=1 --timeout=60 \
  --add-volume="name=model,type=cloud-storage,bucket=$BUCKET,readonly=true" \
  --add-volume-mount=volume=model,mount-path=/model \
  --set-env-vars="INSUREIQ_ARTIFACTS=/model/$PIN,INSUREIQ_METADATA_SHA256=$PIN,INSUREIQ_REQUESTS_PER_MINUTE=60"
url=$(gcloud run services describe insureiq-api --project="$PROJECT" --region="$REGION" --format='value(status.url)')
echo "url=$url" >> "$GITHUB_OUTPUT"
