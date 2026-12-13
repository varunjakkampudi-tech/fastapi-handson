"""Topic: Middleware — measuring the time until the app produces a response."""
import asyncio

from fastapi import APIRouter

router = APIRouter(prefix="/middleware", tags=["middleware"])


@router.get("/")
async def index():
    return {"topic": "middleware", "note": "check the X-Process-Time response header (added in main.py)"}


@router.get("/slow")
async def slow_endpoint():
    await asyncio.sleep(0.2)
    return {"note": "this endpoint is intentionally slow to show timing middleware"}
