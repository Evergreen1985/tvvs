import asyncio
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime

from app.config import settings
from app.database import init_db
from app.api import validation, review, analytics, leads, auth, email, registry, studies, reports, feedback, journey, documents, model_config, demo
from app.api import ws as ws_router
from app.api import queue as queue_router
from app.api import client_portal
from app.ws_manager import manager as ws_manager


async def _sla_breach_checker():
    """Runs every 60s — broadcasts alerts for overdue review items."""
    from app.database import SessionLocal
    from app.models.db_models import ReviewQueue, ValidationCase
    from datetime import timedelta

    # Cooldown cache: case_id -> last broadcast time. Re-alerts after 4 hours.
    _breach_alerted: dict = {}
    _warn_alerted: dict = {}
    _BREACH_COOLDOWN = 4 * 3600   # seconds
    _WARN_COOLDOWN   = 15 * 60    # re-warn every 15 min max

    while True:
        await asyncio.sleep(60)
        try:
            db = SessionLocal()
            now = datetime.utcnow()
            overdue = (
                db.query(ReviewQueue)
                .filter(ReviewQueue.is_resolved == False)
                .filter(ReviewQueue.sla_deadline != None)
                .filter(ReviewQueue.sla_deadline < now)
                .all()
            )
            for item in overdue:
                last = _breach_alerted.get(item.case_id)
                if last and (now - last).total_seconds() < _BREACH_COOLDOWN:
                    continue
                _breach_alerted[item.case_id] = now
                case = db.query(ValidationCase).filter(ValidationCase.id == item.case_id).first()
                overdue_mins = int((now - item.sla_deadline).total_seconds() / 60)
                ws_manager.broadcast_sync({
                    "type": "sla_breach",
                    "case_number": case.case_number if case else item.case_id[:8],
                    "case_id": item.case_id,
                    "priority": item.priority,
                    "overdue_minutes": overdue_mins,
                })

            # Warning: cases due within next 15 minutes
            warn_window = now + timedelta(minutes=15)
            warning = (
                db.query(ReviewQueue)
                .filter(ReviewQueue.is_resolved == False)
                .filter(ReviewQueue.sla_deadline != None)
                .filter(ReviewQueue.sla_deadline >= now)
                .filter(ReviewQueue.sla_deadline <= warn_window)
                .all()
            )
            for item in warning:
                last = _warn_alerted.get(item.case_id)
                if last and (now - last).total_seconds() < _WARN_COOLDOWN:
                    continue
                _warn_alerted[item.case_id] = now
                case = db.query(ValidationCase).filter(ValidationCase.id == item.case_id).first()
                mins_left = int((item.sla_deadline - now).total_seconds() / 60)
                ws_manager.broadcast_sync({
                    "type": "sla_warning",
                    "case_number": case.case_number if case else item.case_id[:8],
                    "case_id": item.case_id,
                    "priority": item.priority,
                    "minutes_left": mins_left,
                })
            db.close()
        except Exception:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_production()
    init_db()
    _seed_data_if_empty()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Give WebSocket manager a reference to the running event loop
    ws_manager.set_loop(asyncio.get_event_loop())

    # Start async processing queue workers
    from app.modules.processing_queue import queue_manager
    queue_manager._worker_count = settings.QUEUE_WORKERS
    queue_manager.start()

    # Start SLA breach checker background task
    sla_task = asyncio.create_task(_sla_breach_checker())

    yield

    sla_task.cancel()
    queue_manager.stop()


def _seed_data_if_empty():
    from app.database import SessionLocal
    from app.models.db_models import ValidationCase, TrafficStudy
    from sqlalchemy.exc import IntegrityError
    db = SessionLocal()
    try:
        if settings.SEED_DEMO_DATA and db.query(ValidationCase).count() == 0:
            from app.seed import seed_all
            seed_all(db)
        if settings.SEED_DEMO_DATA and db.query(TrafficStudy).count() == 0:
            from app.seed_studies import seed_traffic_studies
            seed_traffic_studies(db)
        from app.models.db_models import LocationRoute
        if db.query(LocationRoute).count() == 0:
            try:
                from app.seed_routes import seed_location_routes
                seed_location_routes(db)
            except IntegrityError:
                db.rollback()
        from app.models.db_models import ModelConfig
        if db.query(ModelConfig).count() == 0:
            _seed_model_configs(db)
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning("Seed skipped: %s", e)
        db.rollback()
    finally:
        db.close()


def _seed_model_configs(db):
    """Insert default (free) provider for every pipeline stage."""
    from app.models.db_models import ModelConfig, gen_uuid
    from app.modules.model_router import STAGES, PROVIDERS
    from sqlalchemy.exc import IntegrityError
    try:
        for stage_id, stage_meta in STAGES.items():
            provider = stage_meta["default_provider"]
            db.add(ModelConfig(
                id=gen_uuid(), stage=stage_id, provider=provider,
                is_paid=PROVIDERS.get(provider, {}).get("is_paid", False),
                enabled=True, updated_by="system",
            ))
        db.commit()
    except IntegrityError:
        db.rollback()


_is_prod = settings.ENVIRONMENT == "production"
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if not _cors_origins:
    _cors_origins = ["http://localhost"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(validation.router)
app.include_router(review.router)
app.include_router(analytics.router)
app.include_router(leads.router)
app.include_router(email.router)
app.include_router(registry.router)
app.include_router(studies.router)
app.include_router(reports.router)
app.include_router(feedback.router)
app.include_router(journey.router)
app.include_router(documents.router)
app.include_router(model_config.router)
app.include_router(queue_router.router)
app.include_router(client_portal.router)
app.include_router(demo.router)
app.include_router(ws_router.router)


@app.get("/")
def root():
    return {
        "system": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "version": settings.VERSION}
