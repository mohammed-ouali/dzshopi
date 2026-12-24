import re
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared.enums import OrderStatus


class OrderItemCreate(BaseModel):
    product_variant_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=150)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    customer_phone: str = Field(..., min_length=10, max_length=10)
    wilaya: str = Field(..., min_length=1, max_length=100)
    delivery_desk: str = Field(..., min_length=1, max_length=200)
    items: list[OrderItemCreate] = Field(..., min_length=1)

    @field_validator("first_name", "last_name", "wilaya", "delivery_desk")
    @classmethod
    def strip_and_require_non_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("customer_phone")
    @classmethod
    def validate_dz_phone(cls, value: str) -> str:
        cleaned = re.sub(r"[\s\-]", "", value.strip())
        if not cleaned.isdigit() or len(cleaned) != 10:
            raise ValueError("Phone number must be exactly 10 digits.")
        if not re.match(r"^0[2567]\d{8}$", cleaned):
            raise ValueError("Invalid phone number")
        return cleaned


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_variant_id: int | None
    product_name: str
    variant_attributes: dict[str, Any]
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    first_name: str
    last_name: str
    customer_phone: str
    wilaya: str
    delivery_desk: str
    status: OrderStatus
    payment_method: str
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    created_at: datetime
    updated_at: datetime


class OrderDetailResponse(OrderResponse):
    items: list[OrderItemResponse] = Field(default_factory=list)
