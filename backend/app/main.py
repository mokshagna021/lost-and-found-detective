from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import admin, ai_investigation, auth, found_items, lost_items, matches, notifications, recovery, verification
from app.core.config import get_settings
from app.db.repository import get_store
from app.seed.demo_data import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Path(settings.LOCAL_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    store = get_store()
    seed_demo_data(store)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="The Lost & Found Detective API",
        description="AI-powered multi-agent campus lost and found investigation, matching, verification, and recovery platform.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    upload_dir = Path(settings.LOCAL_UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/api/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

    app.include_router(auth.router, prefix="/api")
    app.include_router(lost_items.router, prefix="/api")
    app.include_router(found_items.router, prefix="/api")
    app.include_router(ai_investigation.router, prefix="/api")
    app.include_router(matches.router, prefix="/api")
    app.include_router(verification.router, prefix="/api")
    app.include_router(notifications.router, prefix="/api")
    app.include_router(recovery.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "database_backend": settings.DATABASE_BACKEND,
            "gemini_configured": settings.has_gemini_key,
        }

    return app


app = create_app()
