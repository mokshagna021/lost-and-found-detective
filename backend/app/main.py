from contextlib import asynccontextmanager
import hashlib
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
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

    app.add_middleware(GZipMiddleware, minimum_size=500)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_and_cache_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if response.status_code == 200 and (
            request.url.path.startswith("/assets/") or request.url.path.startswith("/api/uploads/")
        ):
            response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
        return response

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

    # Serve built React frontend in single-container Cloud Run / Render deployments
    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    index_file = dist_dir / "index.html"
    if dist_dir.is_dir() and index_file.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend_assets")

        cached_index_bytes = index_file.read_bytes()
        cached_index_etag = f'"{hashlib.sha256(cached_index_bytes).hexdigest()[:16]}"'

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str, request: Request):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API route not found")
            candidate = (dist_dir / full_path).resolve()
            if full_path and str(candidate).startswith(str(dist_dir.resolve())) and candidate.is_file():
                return FileResponse(str(candidate))
            if request.headers.get("if-none-match") == cached_index_etag:
                return Response(
                    status_code=304,
                    headers={
                        "ETag": cached_index_etag,
                        "Cache-Control": "public, max-age=60, stale-while-revalidate=300",
                    },
                )
            return Response(
                content=cached_index_bytes,
                media_type="text/html; charset=utf-8",
                headers={
                    "ETag": cached_index_etag,
                    "Cache-Control": "public, max-age=60, stale-while-revalidate=300",
                },
            )

    return app


app = create_app()
