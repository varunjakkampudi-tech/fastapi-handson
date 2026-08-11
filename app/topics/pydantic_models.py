"""Topic: Pydantic Models (v2) — request/response schemas, validators, nested models."""
from pydantic import BaseModel, EmailStr, field_validator
from fastapi import APIRouter

router = APIRouter(prefix="/pydantic", tags=["pydantic"])


class Address(BaseModel):
    city: str
    zip_code: str


class UserIn(BaseModel):
    name: str
    email: EmailStr             # validates a real email shape
    age: int
    address: Address | None = None  # nested model, optional

    @field_validator("age")
    @classmethod
    def age_must_be_adult(cls, v: int) -> int:
        if v < 18:
            raise ValueError("must be 18 or older")
        return v


class UserOut(BaseModel):
    id: int
    name: str
    # email is intentionally excluded from the response model — never leak more than needed


@router.post("/users", response_model=UserOut)
async def create_user(user: UserIn):
    # `user` arrives already validated and type-converted — no manual checks needed.
    return UserOut(id=1, name=user.name)
