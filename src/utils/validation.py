import re
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime

class CustomerRawSchema(BaseModel):
    customer_uuid: str = Field(..., min_length=5)
    name: str = Field(..., min_length=1)
    email: str
    region: str = Field(..., min_length=1)

    @validator("email")
    def validate_email(cls, v):
        # Clean email and check pattern
        email_clean = str(v).strip().lower()
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email_clean):
            raise ValueError("Invalid email format")
        return email_clean

class ProductRawSchema(BaseModel):
    sku: str = Field(..., min_length=3)
    name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    price: float
    stock_quantity: int

    @validator("price")
    def validate_price(cls, v):
        if v < 0:
            raise ValueError("Price cannot be negative")
        return v

    @validator("stock_quantity")
    def validate_stock(cls, v):
        if v < 0:
            raise ValueError("Stock quantity cannot be negative")
        return v

class OrderItemRawSchema(BaseModel):
    sku: str
    quantity: int
    unit_price: float

    @validator("quantity")
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError("Quantity must be greater than zero")
        return v

    @validator("unit_price")
    def validate_unit_price(cls, v):
        if v < 0:
            raise ValueError("Unit price cannot be negative")
        return v

class OrderRawSchema(BaseModel):
    order_uuid: str = Field(..., min_length=5)
    customer_uuid: str = Field(..., min_length=5)
    order_date: str
    items: List[OrderItemRawSchema]
    currency: str = Field(..., min_length=3, max_length=3)
    status: str
    payment_method: str

    @validator("currency")
    def validate_currency(cls, v):
        return str(v).upper().strip()
