from sqlalchemy.orm import Session
from typing import List, Type, TypeVar, Generic, Optional, Dict, Any
from src.database.models import Customer, Product, Order, OrderItem
from src.utils.logging_config import logger

T = TypeVar("T")

class BaseRepository(Generic[T]):
    """Generic repository implementation for base database operations."""

    def __init__(self, model: Type[T], session: Session):
        self.model = model
        self.session = session

    def add(self, entity: T) -> T:
        """Adds a new entity to the database."""
        self.session.add(entity)
        return entity

    def get_by_id(self, id: int) -> Optional[T]:
        """Gets an entity by its auto-increment ID."""
        return self.session.query(self.model).filter(self.model.id == id).first()

    def list(self, limit: int = 100, offset: int = 0) -> List[T]:
        """Returns a list of all entities in the database with pagination."""
        return self.session.query(self.model).offset(offset).limit(limit).all()

    def delete(self, entity: T) -> None:
        """Deletes an entity from the database."""
        self.session.delete(entity)

class CustomerRepository(BaseRepository[Customer]):
    """Repository handling Customer specific queries."""

    def __init__(self, session: Session):
        super().__init__(Customer, session)

    def get_by_uuid(self, customer_uuid: str) -> Optional[Customer]:
        """Fetch a customer by their unique UUID string."""
        return self.session.query(Customer).filter(Customer.customer_uuid == customer_uuid).first()

    def get_by_email(self, email: str) -> Optional[Customer]:
        """Fetch a customer by their unique email."""
        return self.session.query(Customer).filter(Customer.email == email).first()

    def upsert(self, customer_data: Dict[str, Any]) -> Customer:
        """
        Inserts customer if it does not exist, updates details if it does.
        """
        existing = self.get_by_uuid(customer_data["customer_uuid"])
        if existing:
            # Update
            existing.name = customer_data["name"]
            existing.email = customer_data["email"]
            existing.region = customer_data["region"]
            return existing
        else:
            # Insert
            new_cust = Customer(
                customer_uuid=customer_data["customer_uuid"],
                name=customer_data["name"],
                email=customer_data["email"],
                region=customer_data["region"]
            )
            self.add(new_cust)
            return new_cust

class ProductRepository(BaseRepository[Product]):
    """Repository handling Product specific queries."""

    def __init__(self, session: Session):
        super().__init__(Product, session)

    def get_by_sku(self, sku: str) -> Optional[Product]:
        """Fetch a product by its unique SKU."""
        return self.session.query(Product).filter(Product.sku == sku).first()

    def upsert(self, product_data: Dict[str, Any]) -> Product:
        """Inserts product if SKU does not exist, updates price and stock if it does."""
        existing = self.get_by_sku(product_data["sku"])
        if existing:
            existing.name = product_data["name"]
            existing.category = product_data["category"]
            existing.price = product_data["price"]
            existing.stock_quantity = product_data["stock_quantity"]
            return existing
        else:
            new_prod = Product(
                sku=product_data["sku"],
                name=product_data["name"],
                category=product_data["category"],
                price=product_data["price"],
                stock_quantity=product_data["stock_quantity"]
            )
            self.add(new_prod)
            return new_prod

class OrderRepository(BaseRepository[Order]):
    """Repository handling Order specific queries."""

    def __init__(self, session: Session):
        super().__init__(Order, session)

    def get_by_uuid(self, order_uuid: str) -> Optional[Order]:
        """Fetch an order by its unique UUID."""
        return self.session.query(Order).filter(Order.order_uuid == order_uuid).first()

    def list_orders(
        self,
        customer_uuid: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Order]:
        """Lists orders with search filters and pagination."""
        query = self.session.query(Order)
        
        if customer_uuid:
            query = query.join(Customer).filter(Customer.customer_uuid == customer_uuid)
        if status:
            query = query.filter(Order.status == status.upper())

        return query.order_by(Order.order_date.desc()).offset(offset).limit(limit).all()

    def count_orders(
        self,
        customer_uuid: Optional[str] = None,
        status: Optional[str] = None
    ) -> int:
        """Counts orders with search filters."""
        query = self.session.query(Order)
        if customer_uuid:
            query = query.join(Customer).filter(Customer.customer_uuid == customer_uuid)
        if status:
            query = query.filter(Order.status == status.upper())
        return query.count()
