"""FastAPI application factory with loopback host/origin guard and static SPA mounting."""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from model_training.api.routes import build_router
from model_training.core.config import RECIPES_DIR, WEB_DIR
from model_training.service import TrainingService, get_service

ALLOWED_HOSTS = {"127.0.0.1", "localhost", "testserver"}


def _is_loopback_origin(origin: str) -> bool:
    parsed = urlparse(origin)
    return parsed.scheme in ("http", "https") and parsed.hostname in ALLOWED_HOSTS


def create_app(service: TrainingService | None = None) -> FastAPI:
    svc = service or get_service()
    app = FastAPI(
        title="model-training",
        version="0.6.0",
        docs_url="/api/docs",
        redoc_url=None,
    )

    @app.middleware("http")
    async def loopback_guard(request: Request, call_next):
        host_header = (request.headers.get("host") or "").split(":")[0].lower()
        if host_header and host_header not in ALLOWED_HOSTS:
            return JSONResponse({"detail": "Only loopback hosts are permitted."}, status_code=403)
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin")
            if origin and (not _is_loopback_origin(origin) or urlparse(origin).netloc.lower() != request.headers.get("host", "").lower()):
                return JSONResponse({"detail": "Cross-origin mutation rejected."}, status_code=403)
        return await call_next(request)

    app.include_router(build_router(svc), prefix="/api/v1")

    assets_dir = WEB_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
    inkling_charts = RECIPES_DIR / "inkling" / "charts"
    if inkling_charts.is_dir():
        app.mount("/recipe-assets/inkling/charts", StaticFiles(directory=str(inkling_charts)), name="inkling-charts")

    @app.get("/favicon.ico", include_in_schema=False)
    def serve_favicon():
        return FileResponse(WEB_DIR / "assets" / "favicon.ico")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/styles.css", include_in_schema=False)
    def serve_css():
        return FileResponse(WEB_DIR / "styles.css", media_type="text/css")

    @app.get("/mode-nav.css", include_in_schema=False)
    def serve_mode_nav_css():
        return FileResponse(WEB_DIR / "mode-nav.css", media_type="text/css")

    @app.get("/stanford.css", include_in_schema=False)
    def serve_stanford_css():
        return FileResponse(WEB_DIR / "stanford.css", media_type="text/css")

    @app.get("/stanford.js", include_in_schema=False)
    def serve_stanford_js():
        return FileResponse(WEB_DIR / "stanford.js", media_type="application/javascript")

    @app.get("/api.js", include_in_schema=False)
    def serve_api_js():
        return FileResponse(WEB_DIR / "api.js", media_type="application/javascript")

    @app.get("/quick.js", include_in_schema=False)
    def serve_quick_js():
        return FileResponse(WEB_DIR / "quick.js", media_type="application/javascript")

    @app.get("/evaluate.js", include_in_schema=False)
    def serve_evaluate_js():
        return FileResponse(WEB_DIR / "evaluate.js", media_type="application/javascript")

    @app.get("/app.js", include_in_schema=False)
    def serve_app_js():
        return FileResponse(WEB_DIR / "app.js", media_type="application/javascript")

    return app
