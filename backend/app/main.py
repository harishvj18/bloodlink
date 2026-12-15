import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.core.config import settings
from app.database.session import SessionLocal, ensure_schema, get_db
from app.routes import admin, auth, donor, hospital, notifications, public
from app.services.donation_service import ensure_achievements
from app.services.escalation_service import run_escalation_check
from app.services.seed_service import seed_if_empty

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger("bloodlink")

ensure_schema()
with SessionLocal() as _db:
    ensure_achievements(_db)


def initialize_database_on_startup() -> None:
    """Ensure schema/achievements exist and optionally seed demo data on first start."""
    ensure_schema()
    with SessionLocal() as db:
        ensure_achievements(db)
        if settings.SEED_ON_START:
            seeded = seed_if_empty(db)
            if seeded:
                logger.info("Initial demo dataset seeded on first start (SEED_ON_START=true).")


async def _escalation_loop() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            with SessionLocal() as db:
                result = run_escalation_check(db, force=False)
                if result["escalated_count"] > 0:
                    logger.info("Auto-escalated %s request(s)", result["escalated_count"])
        except Exception:
            logger.exception("Auto-escalation background loop error")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.is_production and settings.SECRET_KEY == "bloodlink-dev-secret-change-before-any-real-deployment":
        logger.warning("Using default development SECRET_KEY in production. Set a strong SECRET_KEY env var.")
    initialize_database_on_startup()
    task = asyncio.create_task(_escalation_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="BloodLink API", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(self), camera=(), microphone=()")
    response.headers.setdefault("X-XSS-Protection", "1; mode=block")
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError):
    parts = []
    for error in exc.errors():
        loc = ".".join(str(item) for item in error.get("loc", []) if item != "body")
        message = error.get("msg", "Invalid value")
        parts.append(f"{loc}: {message}" if loc else message)
    return JSONResponse(status_code=422, content={"detail": "; ".join(parts) or "Invalid input"})


@app.exception_handler(IntegrityError)
async def integrity_handler(_request: Request, _exc: IntegrityError):
    logger.exception("Database integrity error")
    return JSONResponse(status_code=409, content={"detail": "That record conflicts with existing data"})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception:
        logger.exception("Health check database query failed")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unavailable"})


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(donor.router, prefix="/donor", tags=["donor"])
app.include_router(hospital.router, prefix="/hospital", tags=["hospital"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])
app.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
app.include_router(public.router, prefix="/public", tags=["public"])
