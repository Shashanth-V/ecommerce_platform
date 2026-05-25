from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from src.database.connection import db_manager, get_db
from src.database.repository import OrderRepository
from src.api.schemas.api_schemas import OrderResponse

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.get("/", response_model=List[OrderResponse])
@router.get("", response_model=List[OrderResponse])
def list_orders(
    customer_uuid: Optional[str] = Query(None, description="Filter by customer UUID"),
    status: Optional[str] = Query(None, description="Filter by order status (e.g. COMPLETED, CANCELLED)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Lists orders with support for optional search filtering and pagination."""
    repo = OrderRepository(db)
    orders = repo.list_orders(customer_uuid=customer_uuid, status=status, limit=limit, offset=offset)
    return orders

@router.get("/{order_uuid}", response_model=OrderResponse)
def get_order(order_uuid: str, db: Session = Depends(get_db)):
    """Retrieves a single order by its UUID, including nested order item rows."""
    repo = OrderRepository(db)
    order = repo.get_by_uuid(order_uuid)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
