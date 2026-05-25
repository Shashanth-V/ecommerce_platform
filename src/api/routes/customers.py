from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from src.database.connection import db_manager, get_db
from src.database.repository import CustomerRepository
from src.database.models import Customer
from src.api.schemas.api_schemas import CustomerResponse, CustomerCreate

router = APIRouter(prefix="/customers", tags=["Customers"])

@router.post("/", response_model=CustomerResponse, status_code=210)
@router.post("", response_model=CustomerResponse, status_code=201)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    """Creates a new customer record."""
    repo = CustomerRepository(db)
    existing = repo.get_by_uuid(customer.customer_uuid)
    if existing:
        raise HTTPException(status_code=400, detail=f"Customer with UUID {customer.customer_uuid} already exists")
    
    existing_email = repo.get_by_email(customer.email)
    if existing_email:
        raise HTTPException(status_code=400, detail=f"Customer with email {customer.email} already exists")

    new_cust = Customer(
        customer_uuid=customer.customer_uuid,
        name=customer.name,
        email=customer.email,
        region=customer.region
    )
    repo.add(new_cust)
    db.flush()
    return new_cust

@router.get("/", response_model=List[CustomerResponse])
@router.get("", response_model=List[CustomerResponse])
def list_customers(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Lists all customers with pagination."""
    repo = CustomerRepository(db)
    return repo.list(limit=limit, offset=offset)

@router.get("/{customer_uuid}", response_model=CustomerResponse)
def get_customer(customer_uuid: str, db: Session = Depends(get_db)):
    """Retrieves a single customer by UUID."""
    repo = CustomerRepository(db)
    cust = repo.get_by_uuid(customer_uuid)
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")
    return cust
