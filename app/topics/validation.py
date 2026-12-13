"""Topic: Validation — request body validation, custom error responses."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field

router = APIRouter(prefix="/validation", tags=["validation"])


class Product(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0, description="Must be greater than 0")
    quantity: int = Field(..., ge=0)


class ProductCreated(BaseModel):
    created: Product


class ProductSummary(BaseModel):
    id: int
    name: str


class ProductNotFound(BaseModel):
    detail: str


@router.post("/products", response_model=ProductCreated)
async def create_product(product: Product) -> ProductCreated:
    # If the body doesn't match Product's rules, FastAPI returns 422 automatically
    # with a detailed JSON body pointing at exactly which field failed and why.
    return ProductCreated(created=product)


@router.get(
    "/products/{product_id}",
    response_model=ProductSummary,
    responses={404: {"model": ProductNotFound, "description": "Sample product not found"}},
)
async def get_product(product_id: Annotated[int, Path(ge=1)]) -> ProductSummary:
    if product_id > 1000:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return ProductSummary(id=product_id, name="Sample Product")
