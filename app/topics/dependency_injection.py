"""Topic: Dependency Injection — Depends, yield-based cleanup, sub-dependencies, overrides."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

router = APIRouter(prefix="/di", tags=["dependency-injection"])


def get_fake_db():
    print("[di] opening fake db session")
    db = {"connected": True}
    try:
        yield db  # this is the value injected into the route
    finally:
        # FastAPI 0.110–0.115 tears down this dependency before ASGI sends the response.
        print("[di] closing fake db session")


def pagination(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    return {"skip": skip, "limit": limit}


# A sub-dependency: depends on `pagination`, adds one more computed value
def pagination_with_total(page: dict = Depends(pagination)):
    return {**page, "note": "sub-dependency built on top of pagination"}


@router.get("/items")
async def list_items(db: dict = Depends(get_fake_db), page: dict = Depends(pagination_with_total)):
    return {"db_connected": db["connected"], "page": page}


class Verifier:
    """Class-based dependency — useful when the dependency itself needs configuration."""
    def __init__(self, required_role: str):
        self.required_role = required_role

    def __call__(self, role: str = "guest"):
        return role == self.required_role


require_admin = Verifier("admin")


@router.get("/admin-check")
async def admin_check(is_admin: bool = Depends(require_admin)):
    return {"is_admin": is_admin}
