"""
CareFlow AI — FastAPI Backend
AI-powered nursing care platform
"""

from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import settings
from persistence.database import init_db
from security import validate_security_configuration
from services.key_management import validate_encryption_configuration
from routers.audit import router as audit_router
from routers.clinical import router as clinical_router
from routers.evaluations import router as evaluations_router
from routers.health import router as health_router
from routers.interoperability import router as interoperability_router
from routers.integrations import router as integrations_router
from routers.quality import router as quality_router
from routers.reviews import router as reviews_router
from routers.safety import router as safety_router
from routers.session import router as session_router
from routers.offline import router as offline_router
from routers.shifts import router as shifts_router
from routers.sis import router as sis_router
from routers.voice import router as voice_router
from routers.demo import router as demo_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_security_configuration()
    validate_encryption_configuration()
    init_db()
    yield

app = FastAPI(
    title="CareFlow AI",
    description="Reviewable AI workflows for nursing documentation, safety monitoring, care planning, and staffing.",
    version="2.9.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def defensive_response_headers(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "")[:120] or str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), geolocation=(), payment=(), usb=()"
    if request.url.path.startswith(("/api/", "/health")):
        response.headers["Cache-Control"] = "no-store"
    if settings.ENVIRONMENT != "development":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Routers
app.include_router(health_router)
app.include_router(audit_router)
app.include_router(clinical_router)
app.include_router(evaluations_router)
app.include_router(interoperability_router)
app.include_router(integrations_router)
app.include_router(quality_router)
app.include_router(reviews_router)
app.include_router(safety_router)
app.include_router(session_router)
app.include_router(offline_router)
app.include_router(shifts_router)
app.include_router(sis_router)
app.include_router(voice_router)
app.include_router(demo_router)

frontend_dist = Path(settings.FRONTEND_DIST_DIR).resolve() if settings.FRONTEND_DIST_DIR else None
frontend_index = frontend_dist / "index.html" if frontend_dist else None
frontend_available = bool(frontend_index and frontend_index.is_file())

if frontend_available and (frontend_dist / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="frontend-assets")


@app.get("/")
async def root():
    if frontend_available:
        return FileResponse(frontend_index)
    return {
        "name": "CareFlow AI Backend",
        "status": "running",
        "docs": "/docs",
    }


if frontend_available:
    @app.get("/{full_path:path}", include_in_schema=False)
    async def frontend_route(full_path: str):
        candidate = (frontend_dist / full_path).resolve()
        try:
            candidate.relative_to(frontend_dist)
        except ValueError:
            return FileResponse(frontend_index)
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(frontend_index)
