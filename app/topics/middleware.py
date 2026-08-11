"""Topic: Middleware — request timing, custom headers, and CORS setup shown in main.py."""
import time
from fastapi import APIRouter, Request

router = APIRouter(prefix="/middleware", tags=["middleware"])


@router.get("/")
async def index():
    return {"topic": "middleware", "note": "check the X-Process-Time response header (added in main.py)"}


@router.get("/slow")
async def slow_endpoint():
    import asyncio
    await asyncio.sleep(0.2)
    return {"note": "this endpoint is intentionally slow to show timing middleware"}
