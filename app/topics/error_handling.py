"""Topic: Error Handling — HTTPException, custom exception classes, exception handlers."""
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/errors", tags=["error-handling"])


class OutOfStockError(Exception):
    """A domain-specific error — handled globally in main.py via an exception handler."""
    def __init__(self, product: str):
        self.product = product


@router.get("/http-exception")
async def raise_http_exception():
    raise HTTPException(status_code=404, detail="Resource not found", headers={"X-Error-Type": "not-found"})


@router.get("/custom-exception")
async def raise_custom_exception():
    # Not caught here — bubbles up to the global handler registered in main.py,
    # which turns it into a consistent JSON error response.
    raise OutOfStockError(product="Widget")


@router.get("/validated/{count}")
async def validated_count(count: int):
    if count < 0:
        raise HTTPException(status_code=400, detail="count must be non-negative")
    return {"count": count}
