"""Topic: Error Handling — HTTPException, custom exception classes, exception handlers."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/errors", tags=["error-handling"])


class HttpErrorBody(BaseModel):
    detail: str


class StockConflictBody(BaseModel):
    error: str


class OutOfStockError(Exception):
    """A domain-specific error — handled globally in main.py via an exception handler."""
    def __init__(self, product: str):
        self.product = product


@router.get(
    "/http-exception",
    status_code=404,
    response_model=HttpErrorBody,
    response_description="Resource not found",
    responses={
        404: {
            "headers": {
                "X-Error-Type": {
                    "description": "Machine-readable reason for this example.",
                    "schema": {"type": "string", "enum": ["not-found"]},
                }
            }
        }
    },
)
async def raise_http_exception():
    raise HTTPException(status_code=404, detail="Resource not found", headers={"X-Error-Type": "not-found"})


@router.get(
    "/custom-exception",
    status_code=409,
    response_model=StockConflictBody,
    response_description="Product out of stock",
)
async def raise_custom_exception():
    # Not caught here — bubbles up to the global handler registered in main.py,
    # which turns it into a consistent JSON error response.
    raise OutOfStockError(product="Widget")


@router.get(
    "/validated/{count}",
    responses={400: {"model": HttpErrorBody, "description": "Negative count"}},
)
async def validated_count(count: int):
    if count < 0:
        raise HTTPException(status_code=400, detail="count must be non-negative")
    return {"count": count}
