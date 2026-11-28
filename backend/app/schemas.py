from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    sku: str | None = Field(default=None, max_length=60)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("O nome do produto é obrigatório.")
        return value

class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    sku: str | None
    price: Decimal
    stock_quantity: int
    created_at: datetime
