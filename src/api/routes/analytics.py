from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from src.database.connection import db_manager, get_db
from src.services.analytics_service import AnalyticsService
from src.api.schemas.api_schemas import (
    CoreKPIsResponse, MonthlyRevenueResponse, RegionalSalesResponse,
    TopProductResponse, CustomerRetentionResponse, OrderTrendResponse
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/kpis", response_model=CoreKPIsResponse)
def get_kpis(db: Session = Depends(get_db)):
    """Calculates core business performance KPIs (Total revenue, active customers, order counts, AOV)."""
    service = AnalyticsService(db)
    return service.get_core_kpis()

@router.get("/monthly-revenue", response_model=List[MonthlyRevenueResponse])
def get_monthly_revenue(db: Session = Depends(get_db)):
    """Retrieves monthly revenue distribution."""
    service = AnalyticsService(db)
    return service.get_monthly_revenue_report()

@router.get("/regional-sales", response_model=List[RegionalSalesResponse])
def get_regional_sales(db: Session = Depends(get_db)):
    """Retrieves total sales mapped by customer region."""
    service = AnalyticsService(db)
    return service.get_regional_sales()

@router.get("/top-products", response_model=List[TopProductResponse])
def get_top_products(
    limit: int = Query(5, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Retrieves the top performing products by quantity/revenue."""
    service = AnalyticsService(db)
    return service.get_top_selling_products(limit=limit)

@router.get("/customer-retention", response_model=CustomerRetentionResponse)
def get_customer_retention(db: Session = Depends(get_db)):
    """Calculates customer cohort retention metrics (repeat buyer rates)."""
    service = AnalyticsService(db)
    return service.get_customer_retention_metrics()

@router.get("/order-trends", response_model=List[OrderTrendResponse])
def get_order_trends(db: Session = Depends(get_db)):
    """Calculates daily sales trends for the last 30 active days."""
    service = AnalyticsService(db)
    return service.get_order_trends()
