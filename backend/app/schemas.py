
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


MembershipRole = Literal["owner", "admin", "manager", "employee", "accountant"]


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("O nome é obrigatório.")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(
        min_length=3,
        max_length=100,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    nif: str | None = Field(default=None, max_length=30)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("O nome da empresa é obrigatório.")
        return value


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    nif: str | None
    is_active: bool
    created_at: datetime


class MembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    organization_id: int
    role: MembershipRole
    is_active: bool
    created_at: datetime


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=120)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("O nome do produto é obrigatório.")
        return value


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=2, max_length=120)
    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("O nome do produto não pode ser null.")
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("O nome do produto é obrigatório.")
        return value

    @field_validator("price", mode="before")
    @classmethod
    def validate_price_not_null(cls, value):
        if value is None:
            raise ValueError("O preço do produto não pode ser null.")
        return value


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sku: str | None
    price: Decimal
    stock_quantity: int
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class StockMovementCreate(BaseModel):
    movement_type: Literal["entry", "exit"]
    quantity: int = Field(gt=0)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class StockMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    product_id: int
    user_id: int
    movement_type: Literal["entry", "exit", "opening"]
    quantity: int
    stock_before: int
    stock_after: int
    notes: str | None
    created_at: datetime


class BusinessPartyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    nif: str | None = Field(default=None, max_length=30)
    phone: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    contact_person: str | None = Field(default=None, max_length=160)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("O nome é obrigatório.")
        return value

    @field_validator(
        "nif", "phone", "email", "address", "contact_person",
        mode="before",
    )
    @classmethod
    def normalize_optional_fields(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


class BusinessPartyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    nif: str | None = Field(default=None, max_length=30)
    phone: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    contact_person: str | None = Field(default=None, max_length=160)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("O nome não pode ser nulo.")
        value = value.strip()
        if not value:
            raise ValueError("O nome é obrigatório.")
        return value

    @field_validator(
        "nif", "phone", "email", "address", "contact_person",
        mode="before",
    )
    @classmethod
    def normalize_optional_fields(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


class BusinessPartyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    name: str
    nif: str | None
    phone: str | None
    email: EmailStr | None
    address: str | None
    contact_person: str | None
    is_active: bool
    created_at: datetime


class CustomerCreate(BusinessPartyCreate):
    pass


class CustomerUpdate(BusinessPartyUpdate):
    pass


class CustomerRead(BusinessPartyRead):
    pass


class SupplierCreate(BusinessPartyCreate):
    pass


class SupplierUpdate(BusinessPartyUpdate):
    pass


class SupplierRead(BusinessPartyRead):
    pass
