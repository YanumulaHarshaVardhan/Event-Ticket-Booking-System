"""FastAPI application factory, operational health check, and optional SPA hosting."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.events import router as events_router


def _resolve_frontend_dist(
    explicit_dir: Path | str | None,
    settings: Settings,
) -> Path | None:
    """Locate a built React dist directory when combined single-URL hosting is configured."""
    target = explicit_dir if explicit_dir is not None else settings.frontend_dist_dir
    if not target:
        return None

    resolved = Path(target).resolve()
    if (resolved / "index.html").is_file():
        return resolved
    return None


def _mount_spa(application: FastAPI, dist_dir: Path) -> None:
    """Serve static frontend assets and SPA client-side routes without shadowing API paths."""
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    index_file = dist_dir / "index.html"

    @application.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")

        if full_path:
            target = (dist_dir / full_path).resolve()
            if target.is_relative_to(dist_dir) and target.is_file():
                return FileResponse(target)

        return FileResponse(index_file)


def create_app(
    settings_override: Settings | None = None,
    frontend_dist_dir: Path | str | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = settings_override or get_settings()
    configure_logging(settings.log_level)
    logger = get_logger("main")

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    register_exception_handlers(application)
    application.include_router(auth_router)
    application.include_router(events_router)
    application.include_router(bookings_router)

    @application.get("/health", tags=["health"], summary="Health check")
    def health_check() -> dict[str, str]:
        """Return basic application liveness status without sensitive metadata."""
        return {"status": "ok"}

    dist_dir = _resolve_frontend_dist(frontend_dist_dir, settings)
    if dist_dir is not None:
        _mount_spa(application, dist_dir)
        logger.info("Combined SPA hosting enabled", extra={"event": "app.spa_mounted"})

    logger.info("Application initialized", extra={"event": "app.startup"})
    return application


app = create_app()
