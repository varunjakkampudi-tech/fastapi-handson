"""Main app — mounts one router per topic, plus global middleware/exception handler (ASGI Internals)."""
import time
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
from app.topics.error_handling import OutOfStockError

app = FastAPI(title="FastAPI Hands-On", description="Topic-by-topic runnable companion to the FastAPI guide.")


# ---- Middleware (ASGI): runs for EVERY request, wrapping the whole request/response cycle ----
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}"
    return response


# ---- Global exception handler for our custom domain error ----
@app.exception_handler(OutOfStockError)
async def out_of_stock_handler(request: Request, exc: OutOfStockError):
    return JSONResponse(status_code=409, content={"error": f"{exc.product} is out of stock"})


@app.get("/")
async def index():
    return {
        "message": "FastAPI Hands-On — see /docs for interactive Swagger UI",
        "topics": [r.path for r in app.routes if hasattr(r, "tags") and r.tags],
    }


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
    app.include_router(router)
