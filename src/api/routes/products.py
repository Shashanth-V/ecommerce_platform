from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from src.database.connection import db_manager, get_db
from src.database.repository import ProductRepository
from src.database.models import Product
from src.api.schemas.api_schemas import ProductResponse, ProductCreate

router = APIRouter(prefix="/products", tags=["Products"])

@router.post("/", response_model=ProductResponse, status_code=201)
@router.post("", response_model=ProductResponse, status_code=201)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """Creates a new product record."""
    repo = ProductRepository(db)
    existing = repo.get_by_sku(product.sku)
    if existing:
        raise HTTPException(status_code=400, detail=f"Product with SKU {product.sku} already exists")

    new_prod = Product(
        sku=product.sku.upper().strip(),
        name=product.name.strip(),
        category=product.category.strip(),
        price=product.price,
        stock_quantity=product.stock_quantity
    )
    repo.add(new_prod)
    db.flush()
    return new_prod

@router.get("/", response_model=List[ProductResponse])
@router.get("", response_model=List[ProductResponse])
def list_products(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Lists all products with pagination."""
    repo = ProductRepository(db)
    return repo.list(limit=limit, offset=offset)

@router.get("/{sku}", response_model=ProductResponse)
def get_product(sku: str, db: Session = Depends(get_db)):
    """Retrieves a single product by SKU."""
    repo = ProductRepository(db)
    prod = repo.get_by_sku(sku.upper().strip())
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return prod
