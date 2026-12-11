"""ASGI composition root. Start from the repository root."""

import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from time import monotonic
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import Settings
from .db import Store
from .predictor import Predictor
from .schemas import Batch, Comparison, Explanation, Prediction, Profile, Scenarios
from .telemetry import Telemetry

log = logging.getLogger("uvicorn.error.insureiq")


def failure(request: Request, status: int) -> JSONResponse:
    messages = {
        401: "Authentication required",
        404: "Route unavailable",
        405: "Method unavailable",
        411: "A fixed Content-Length is required",
        413: "Payload too large",
        422: "Invalid request fields or batch size",
        429: "Request limit reached",
        503: "Service unavailable",
    }
    return JSONResponse(
        {
            "code": status,
            "message": messages.get(status, "Request failed"),
            "request_id": request.state.request_id,
        },
        status_code=status,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    registry = CollectorRegistry()
    telemetry = Telemetry(registry)
    reference_path = Path("docs/drift.json")
    reference = (
        json.loads(reference_path.read_bytes()) if reference_path.exists() else {}
    )
    counts = Counter(
        "insureiq_requests", "Requests", ["route", "status"], registry=registry
    )
    latency = Histogram(
        "insureiq_duration_seconds", "Handler duration", ["route"], registry=registry
    )
    clients: dict[str, int] = {}
    minute = -1

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.predictor = None
        store = Store(config.database_url.get_secret_value())
        app.state.store = store
        try:
            service = Predictor(config)
            store.register(service)
            app.state.predictor = service
        except Exception as exc:  # noqa: BLE001 - keep liveness available for any bundle failure
            log.error(
                json.dumps({"event": "startup_failed", "type": type(exc).__name__})
            )
        try:
            yield
        finally:
            store.engine.dispose()

    app = FastAPI(title="InsureIQ", version="1.0.0", lifespan=lifespan)
    app.router.redirect_slashes = False

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> Response:
        telemetry.invalid.inc()
        telemetry.missing.inc(sum(e["type"] == "missing" for e in exc.errors()))
        return failure(request, 422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> Response:
        return failure(request, exc.status_code)

    @app.middleware("http")
    async def observe(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        nonlocal minute
        start = monotonic()
        request.state.request_id = str(uuid4())
        key = request.client.host if request.client else "unknown"
        if int(start // 60) != minute:
            minute = int(start // 60)
            clients.clear()
        if request.url.path not in ("/health", "/ready"):
            if len(clients) >= 10000 and key not in clients:
                key = "overflow"
            clients[key] = clients.get(key, 0) + 1
        else:
            key = ""
        try:
            if key and clients[key] > config.requests_per_minute:
                response: Response = failure(request, 429)
                response.headers["Retry-After"] = str(60 - int(start % 60))
            elif request.method == "POST" and (
                "transfer-encoding" in request.headers
                or not request.headers.get("content-length", "").isdecimal()
            ):
                response = failure(request, 411)
            elif (
                request.method == "POST"
                and int(request.headers["content-length"]) > 131072
            ):
                response = failure(request, 413)
            else:
                response = await call_next(request)
        except Exception:  # noqa: BLE001 - redact unexpected failures at the HTTP boundary
            response = failure(request, 500)
        route = getattr(request.scope.get("route"), "path", "unmatched")
        duration = monotonic() - start
        if request.method == "POST" and route.startswith("/api/v1/"):
            telemetry.timing(duration * 1000)
        counts.labels(route, str(response.status_code)).inc()
        latency.labels(route).observe(duration)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        log.info(
            json.dumps(
                {
                    "request_id": request.state.request_id,
                    "route": route,
                    "status": response.status_code,
                    "duration_ms": round(duration * 1000, 2),
                }
            )
        )
        if app.state.predictor is not None and route.startswith("/api/v1/"):
            try:
                await run_in_threadpool(
                    app.state.store.record, route, response.status_code, duration * 1000
                )
            except (SQLAlchemyError, RuntimeError):
                log.warning('{"event":"metrics_write_failed"}')
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Request-ID"],
    )

    def service() -> Predictor:
        current: Predictor | None = app.state.predictor
        if current is None:
            raise HTTPException(503)
        return current

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    def ready(model: Annotated[Predictor, Depends(service)]) -> dict[str, str]:
        try:
            app.state.store.check()
        except (SQLAlchemyError, RuntimeError):
            raise HTTPException(503) from None
        return {"status": "ready", "version": model.model.version}

    @app.post("/api/v1/predict")
    def predict(
        profile: Profile, model: Annotated[Predictor, Depends(service)]
    ) -> Prediction:
        result = model.predict([profile])
        telemetry.observe([profile], result)
        return result[0]

    @app.post("/api/v1/predict/batch")
    def batch(
        body: Batch, model: Annotated[Predictor, Depends(service)]
    ) -> list[Prediction]:
        if len(body.profiles) > config.batch_limit:
            telemetry.invalid.inc()
            raise HTTPException(422)
        results = model.predict(body.profiles)
        telemetry.observe(body.profiles, results)
        return results

    @app.post("/api/v1/compare")
    def compare(
        body: Scenarios, model: Annotated[Predictor, Depends(service)]
    ) -> Comparison:
        a, b = model.predict([body.profile_a, body.profile_b])
        telemetry.observe([body.profile_a, body.profile_b], [a, b])
        return Comparison(
            a=a, b=b, difference_usd=round(b.estimated_charges - a.estimated_charges, 2)
        )

    @app.post("/api/v1/explain")
    def explain(
        profile: Profile, model: Annotated[Predictor, Depends(service)]
    ) -> Explanation:
        explanation = model.explain(profile)
        telemetry.observe([profile], [explanation.prediction])
        return explanation

    @app.get("/api/v1/models")
    def models(model: Annotated[Predictor, Depends(service)]) -> list[dict[str, Any]]:
        return [
            {
                **model.model.model_dump(),
                "dataset_sha256": model.metadata["dataset_sha256"],
                "trial": model.metadata["trial"],
                "importance": model.importance,
            }
        ]

    @app.get("/api/v1/metrics")
    def metrics(model: Annotated[Predictor, Depends(service)]) -> dict[str, Any]:
        return {
            "version": model.model.version,
            "evaluation": "held-out",
            "scores": model.metrics,
        }

    @app.get("/api/v1/model-card")
    def card(model: Annotated[Predictor, Depends(service)]) -> dict[str, str]:
        return {
            "version": model.model.version,
            "markdown": Path("docs/model_card.md").read_text(encoding="utf-8"),
        }

    @app.get("/api/v1/telemetry")
    def summary(model: Annotated[Predictor, Depends(service)]) -> dict[str, Any]:
        matched = reference.get("train_sha256") == model.metadata["train_sha256"]
        return telemetry.snapshot(reference["reference"] if matched else None)

    @app.get("/api/v1/activity")
    def activity(model: Annotated[Predictor, Depends(service)]) -> list[dict[str, Any]]:
        store: Store = app.state.store
        return store.activity()

    @app.get("/api/v1/drift")
    def drift(model: Annotated[Predictor, Depends(service)]) -> dict[str, Any]:
        store: Store = app.state.store
        return store.latest(model.model.version)

    @app.get("/metrics", response_class=Response)
    def operational(request: Request) -> Response:
        token = config.metrics_token.get_secret_value() if config.metrics_token else ""
        if not token or not compare_digest(
            request.headers.get("authorization", "").encode(),
            f"Bearer {token}".encode(),
        ):
            raise HTTPException(401)
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
