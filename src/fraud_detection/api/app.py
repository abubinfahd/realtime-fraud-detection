"""
FastAPI application definition and lifecycle management.

Configures lifespan startup/shutdown hooks, Redis Pub/Sub streaming bridge,
CORS middleware, WebSocket routing, and real-time fraud prediction API endpoints.
"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fraud_detection.api.routes import alerts, health, metrics, ws
from fraud_detection.api.websocket_manager import manager
from fraud_detection.core.config import settings
from fraud_detection.core.logger import get_logger
from fraud_detection.ml.inference import InferenceEngine
from fraud_detection.rules.rule_engine import RuleEngine
from fraud_detection.schemas.transaction import TransactionEvent
from fraud_detection.storage.postgres_pool import PostgresPool
from fraud_detection.storage.redis_feature_store import RedisFeatureStore
from fraud_detection.storage.redis_publisher import RedisPublisher
from fraud_detection.storage.transaction_repository import TransactionRepository

logger = get_logger(__name__)


class PredictionResponse(BaseModel):
    """Real-time fraud scoring response."""

    transaction_id: str
    status: str = Field(..., description="Decision verdict: APPROVED, FLAGGED, or REJECTED")
    risk_score: float = Field(..., ge=0.0, le=1.0, description="Blended risk score [0, 1]")
    fraud_probability: float = Field(
        ..., ge=0.0, le=1.0, description="Supervised LightGBM probability"
    )
    anomaly_score: float = Field(
        ..., ge=0.0, le=1.0, description="Unsupervised Isolation Forest score"
    )
    latency_ms: float = Field(
        ..., ge=0.0, description="End-to-end inference execution latency in ms"
    )
    rule_violations: list[str] = Field(
        default_factory=list, description="Triggered deterministic rule codes"
    )
    reasons: list[str] = Field(
        default_factory=list, description="Human-readable rule evaluation reasons"
    )


async def _redis_pubsub_bridge(app: FastAPI, redis_publisher: RedisPublisher) -> None:
    """
    Background subscriber task bridging Redis Pub/Sub events to active WebSockets.

    Consumes threat alerts from channel:fraud-alerts and fans out JSON frames
    to all registered WebSocket clients concurrently via ConnectionManager.
    """
    channel = settings.REDIS_ALERTS_CHANNEL
    logger.info("Starting Redis Pub/Sub WebSocket broadcast bridge", extra={"channel": channel})
    try:
        async for raw_message in redis_publisher.subscribe(channel):
            delivered = await manager.broadcast_json(raw_message)
            logger.debug(
                "Broadcasted Redis alert to WebSockets",
                extra={"clients_notified": delivered},
            )
    except asyncio.CancelledError:
        logger.info("Redis Pub/Sub WebSocket bridge cancelled during graceful shutdown")
    except Exception as exc:
        logger.warning(
            "Redis Pub/Sub bridge encountered an unexpected exception",
            extra={"error": str(exc)},
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Initializes the ML inference engine, PostgreSQL pool, Redis publisher,
    and runs the background Redis-to-WebSocket event streaming bridge.
    """
    logger.info(
        "Initializing Real-Time Fraud Detection Gateway", extra={"env": settings.ENVIRONMENT}
    )

    # 1. Initialize & cache ML Inference Engine
    if settings.MODEL_PATH.exists():
        try:
            app.state.inference_engine = InferenceEngine(model_path=settings.MODEL_PATH)
            logger.info("ML Inference Engine successfully cached in app state")
        except (FileNotFoundError, ValueError, KeyError, RuntimeError, OSError) as exc:
            logger.error("Failed to load model bundle into memory", extra={"error": str(exc)})
            app.state.inference_engine = None
    else:
        logger.warning(
            "Model bundle not found. Run 'uv run fraud-train' to train model.",
            extra={"path": str(settings.MODEL_PATH)},
        )
        app.state.inference_engine = None

    # 2. Initialize PostgreSQL persistence layer
    pg_pool = PostgresPool(mock_mode=settings.use_mock_stores)
    await pg_pool.initialize()
    app.state.postgres_pool = pg_pool
    app.state.transaction_repo = TransactionRepository(pg_pool)

    # 3. Initialize Redis Pub/Sub publisher & read-only Feature Store + RuleEngine
    redis_pub = RedisPublisher(mock_mode=settings.use_mock_stores)
    await redis_pub.initialize()
    app.state.redis_publisher = redis_pub

    redis_feature_store = RedisFeatureStore(mock_mode=settings.use_mock_stores)
    await redis_feature_store.initialize()
    app.state.redis_feature_store = redis_feature_store
    app.state.rule_engine = RuleEngine()

    # 4. Launch background Redis-to-WebSocket bridge task
    bridge_task = asyncio.create_task(_redis_pubsub_bridge(app, redis_pub))
    app.state.bridge_task = bridge_task

    yield

    # Graceful Shutdown
    logger.info("Shutting down Real-Time Fraud Detection Gateway")
    bridge_task.cancel()
    try:
        await asyncio.wait_for(bridge_task, timeout=1.0)
    except (asyncio.CancelledError, asyncio.TimeoutError):
        pass

    await redis_feature_store.close()
    await redis_pub.close()
    await pg_pool.close()


def create_app() -> FastAPI:
    """Factory creating and configuring the primary FastAPI application instance."""
    app = FastAPI(
        title="Real-Time Fraud Detection Streaming API",
        description="Event-driven streaming gateway for sub-millisecond fraud scoring, WebSocket alerts, and telemetry.",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Allow local development and dashboard origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include modular sub-routers
    app.include_router(health.router)
    app.include_router(ws.router)
    app.include_router(metrics.router)
    app.include_router(alerts.router)

    # Mount live operations dashboard frontend across local and container paths
    for candidate_dash in [
        Path("/app/dashboard"),
        Path.cwd() / "dashboard",
        Path(__file__).resolve().parent.parent.parent.parent / "dashboard",
    ]:
        if candidate_dash.is_dir():
            app.mount(
                "/dashboard",
                StaticFiles(directory=str(candidate_dash), html=True),
                name="dashboard",
            )
            break

    @app.get("/mlops", response_class=HTMLResponse, tags=["MLOps"])
    async def mlops_dashboard() -> HTMLResponse:
        """Serve live MLOps interactive dashboard with experiment tracking and registry governance."""
        from fraud_detection.mlops.dashboard_renderer import load_mlops_data, render_mlops_html

        engine = getattr(app.state, "inference_engine", None)
        bundle = getattr(engine, "bundle", None) if engine is not None else None
        data = load_mlops_data(model_bundle=bundle)
        html_content = render_mlops_html(data)
        return HTMLResponse(content=html_content)

    @app.get("/api/v1/mlops/status", tags=["MLOps"])
    async def mlops_status() -> dict[str, Any]:
        """Return structured JSON telemetry for MLOps experiment tracking and model registry."""
        from fraud_detection.mlops.dashboard_renderer import load_mlops_data

        engine = getattr(app.state, "inference_engine", None)
        bundle = getattr(engine, "bundle", None) if engine is not None else None
        data = load_mlops_data(model_bundle=bundle)
        return {
            "status": "active",
            "runs_count": len(data.get("runs", [])),
            "runs": data.get("runs", []),
            "registry": data.get("registry", {}),
        }

    @app.get("/", tags=["General"])
    async def root() -> dict[str, Any]:
        """Root endpoint returning service identity and documentation links."""
        return {
            "name": "Real-Time Fraud Detection API",
            "version": "0.1.0",
            "status": "operational",
            "environment": settings.ENVIRONMENT,
            "dashboard": "/dashboard/",
            "mlops_dashboard": "/mlops",
            "docs": "/docs",
            "health": "/healthz",
            "websocket_stream": "/ws/live-stream",
            "metrics": "/api/v1/metrics",
            "recent_alerts": "/api/v1/alerts/recent",
        }

    @app.post(
        "/api/v1/predict",
        response_model=PredictionResponse,
        status_code=status.HTTP_200_OK,
        tags=["Inference"],
    )
    async def predict_transaction(event: TransactionEvent) -> PredictionResponse:
        """
        Evaluate an inbound financial transaction event for fraud risk.

        Extracts canonical 10-dimensional feature vector and scores via hybrid
        supervised (LightGBM) + unsupervised (Isolation Forest) engine.
        """
        engine: InferenceEngine | None = getattr(app.state, "inference_engine", None)
        if engine is None:
            # Attempt on-demand load if model was trained recently
            if settings.MODEL_PATH.exists():
                engine = InferenceEngine(model_path=settings.MODEL_PATH)
                app.state.inference_engine = engine
            else:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Model bundle not loaded. Run 'uv run fraud-train' first.",
                )

        # Retrieve read-only trailing velocity & geolocation context if available
        raw_dict = event.model_dump(mode="json")
        redis_store: RedisFeatureStore | None = getattr(app.state, "redis_feature_store", None)
        velocity: dict[str, float] | None = None
        last_location: dict[str, Any] | None = None
        if redis_store is not None:
            velocity = await redis_store.get_velocity_features(
                user_id=event.user_id,
                current_amount=event.amount,
                timestamp=event.timestamp,
            )
            last_location = await redis_store.get_last_location(event.user_id)

        # Evaluate deterministic compliance/fraud rules and run hybrid scoring
        rule_engine: RuleEngine = getattr(app.state, "rule_engine", None) or RuleEngine()
        rule_result = rule_engine.evaluate(
            transaction=raw_dict,
            velocity=velocity,
            last_location=last_location,
        )
        result = engine.score_transaction(
            transaction=raw_dict,
            velocity=velocity,
            rule_result=rule_result,
        )

        return PredictionResponse(
            transaction_id=event.transaction_id,
            status=result["status"],
            risk_score=result["risk_score"],
            fraud_probability=result["fraud_probability"],
            anomaly_score=result["anomaly_score"],
            latency_ms=result["latency_ms"],
            rule_violations=result["rule_violations"],
            reasons=result["reasons"],
        )

    return app


def main() -> None:
    """CLI launcher for the FastAPI streaming gateway server."""
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description="Real-Time Fraud Detection Gateway")
    parser.add_argument("--host", default="0.0.0.0", help="Binding host address (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Listening port (default: 8000)")
    parser.add_argument(
        "--reload", action="store_true", help="Enable hot reloading for development"
    )
    args = parser.parse_args()

    uvicorn.run(
        "fraud_detection.api.app:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
