"""Topic: Path & Query Parameters — type-validated path/query params, defaults, enums."""
from enum import Enum
from typing import Annotated
from fastapi import APIRouter, Query, Path
from pydantic import StringConstraints

router = APIRouter(prefix="/path-query", tags=["path-query"])


class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"


@router.get("/users/{user_id}")
async def get_user(
    user_id: int = Path(..., ge=1, description="Must be a positive integer"),
    verbose: bool = Query(False, description="Include extra fields"),
):
    # FastAPI validates + converts types automatically — a non-integer user_id
    # returns a 422 before this function even runs.
    data = {"id": user_id}
    if verbose:
        data["extra"] = "verbose details"
    return data


@router.get("/search")
async def search(
    q: Annotated[
        str,
        StringConstraints(strip_whitespace=True),
        Query(min_length=1, max_length=50, description="Search text, trimmed before length validation"),
    ],
    limit: int = Query(10, ge=1, le=100),
    sort: SortOrder = SortOrder.asc,  # enum -> auto-restricted to "asc"/"desc" in the docs
):
    return {"query": q, "limit": limit, "sort": sort}
