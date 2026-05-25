from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime

# ----------------- CUSTOMER SCHEMAS -----------------
class CustomerBase(BaseModel):
    customer_uuid: str = Field(..., example="CUST-001")
    name: str = Field(..., example="John Doe")
    email: str = Field(..., example="john.doe@example.com")
    region: str = Field(..., example="North America")

class CustomerCreate(CustomerBase):
    pass

class CustomerResponse(CustomerBase):
    id: int

    class Config:
        orm_mode = True
        from_attributes = True

# ----------------- PRODUCT SCHEMAS -----------------
class ProductBase(BaseModel):
    sku: str = Field(..., example="PROD-LAP")
    name: str = Field(..., example="Premium Laptop")
    category: str = Field(..., example="Electronics")
    price: float = Field(..., example=1200.00)
    stock_quantity: int = Field(..., example=50)

class ProductCreate(ProductBase):
    pass

class ProductResponse(ProductBase):
    id: int

    class Config:
        orm_mode = True
        from_attributes = True

# ----------------- ORDER SCHEMAS -----------------
class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float
    total_price: float

    class Config:
        orm_mode = True
        from_attributes = True

class OrderResponse(BaseModel):
    id: int
    order_uuid: str
    customer_id: int
    order_date: datetime
    total_amount: float
    currency: str
    exchange_rate_to_usd: float
    status: str
    payment_method: str
    items: List[OrderItemResponse] = []

    class Config:
        orm_mode = True
        from_attributes = True

# ----------------- ANALYTICS SCHEMAS -----------------
class CoreKPIsResponse(BaseModel):
    total_revenue_usd: float
    total_orders: int
    active_customers: int
    average_order_value_usd: float

class MonthlyRevenueResponse(BaseModel):
    year_month: str
    revenue: float
    order_count: int

class RegionalSalesResponse(BaseModel):
    region: str
    revenue: float
    order_count: int

class TopProductResponse(BaseModel):
    sku: str
    name: str
    category: str
    units_sold: int
    revenue: float

class CustomerRetentionResponse(BaseModel):
    total_customers: int
    repeat_customers: int
    retention_rate_pct: float

class OrderTrendResponse(BaseModel):
    date: str
    order_count: int
    revenue: float
