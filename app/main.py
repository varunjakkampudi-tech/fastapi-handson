"""Main app — mounts one router per topic, plus global middleware/exception handler (ASGI Internals)."""
import time
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.topics import (
    path_query_params,
    pydantic_models,
    validation,
    dependency_injection,
    async_concurrency,
    middleware as middleware_topic,
    error_handling,
    database,
    oauth2_jwt,
    background_tasks,
    caching,
)
from app.topics.error_handling import OutOfStockError, StockConflictBody

# ---- Middleware (ASGI): runs for EVERY request, wrapping the whole request/response cycle ----
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}"
    return response


# ---- Global exception handler for our custom domain error ----
async def out_of_stock_handler(request: Request, exc: OutOfStockError):
    body = StockConflictBody(error=f"{exc.product} is out of stock")
    return JSONResponse(status_code=409, content=body.model_dump())


async def index(request: Request):
    return {
        "message": "FastAPI Hands-On — see /docs for interactive Swagger UI",
        "topics": [r.path for r in request.app.routes if hasattr(r, "tags") and r.tags],
    }


def create_app(database_file: Path = database.DEFAULT_DATABASE_FILE) -> FastAPI:
    application = FastAPI(
        title="FastAPI Hands-On",
        description="Topic-by-topic runnable companion to the FastAPI guide.",
        lifespan=database.database_lifespan(database_file),
    )
    application.middleware("http")(add_process_time_header)
    application.add_exception_handler(OutOfStockError, out_of_stock_handler)
    application.get("/")(index)
    for router in (
        path_query_params.router,
        pydantic_models.router,
        validation.router,
        dependency_injection.router,
        async_concurrency.router,
        middleware_topic.router,
        error_handling.router,
        database.router,
        oauth2_jwt.router,
        background_tasks.router,
        caching.router,
    ):
        application.include_router(router)
    return application


app = create_app()
