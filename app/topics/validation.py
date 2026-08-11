"""Topic: Validation — request body validation, custom error responses."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

router = APIRouter(prefix="/validation", tags=["validation"])


class Product(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0, description="Must be greater than 0")
    quantity: int = Field(..., ge=0)


@router.post("/products")
async def create_product(product: Product):
    # If the body doesn't match Product's rules, FastAPI returns 422 automatically
    # with a detailed JSON body pointing at exactly which field failed and why.
    return {"created": product}


@router.get("/products/{product_id}")
async def get_product(product_id: int):
    if product_id > 1000:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return {"id": product_id, "name": "Sample Product"}
