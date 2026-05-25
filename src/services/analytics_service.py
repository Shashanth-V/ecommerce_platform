from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from src.database.models import Customer, Product, Order, OrderItem
from typing import Dict, Any, List

class AnalyticsService:
    """Calculates e-commerce aggregations and business performance KPIs from the database."""

    def __init__(self, session: Session):
        self.session = session

    def get_core_kpis(self) -> Dict[str, Any]:
        """Calculates overarching KPIs: Total Revenue, Orders count, AOV, Customers count."""
        # Total Revenue (USD) for completed orders
        total_rev = self.session.query(func.sum(Order.total_amount))\
            .filter(Order.status == "COMPLETED")\
            .scalar() or 0.0
            
        # Total Orders count
        total_orders = self.session.query(Order).count()
        
        # Active Customers count (placed at least 1 order)
        active_customers = self.session.query(Order.customer_id).distinct().count()
        
        # Average Order Value (AOV)
        completed_orders_count = self.session.query(Order).filter(Order.status == "COMPLETED").count()
        aov = total_rev / completed_orders_count if completed_orders_count > 0 else 0.0

        return {
            "total_revenue_usd": round(total_rev, 2),
            "total_orders": total_orders,
            "active_customers": active_customers,
            "average_order_value_usd": round(aov, 2)
        }

    def get_monthly_revenue_report(self) -> List[Dict[str, Any]]:
        """Calculates monthly revenue totals (USD)."""
        # Group by year and month
        # SQLite vs Postgres extraction support: we can use a string-formatting approach or extract()
        # To make it fully database-agnostic, using func.strftime is SQLite specific, extract is generic.
        # Let's extract year and month using SQLAlchemy extract() which works on Postgres/SQLite
        year_field = extract('year', Order.order_date)
        month_field = extract('month', Order.order_date)
        
        results = self.session.query(
            year_field.label("year"),
            month_field.label("month"),
            func.sum(Order.total_amount).label("revenue"),
            func.count(Order.id).label("order_count")
        ).filter(Order.status == "COMPLETED")\
         .group_by("year", "month")\
         .order_by("year", "month")\
         .all()

        return [
            {
                "year_month": f"{int(row.year)}-{int(row.month):02d}",
                "revenue": round(row.revenue, 2),
                "order_count": row.order_count
            }
            for row in results
        ]

    def get_regional_sales(self) -> List[Dict[str, Any]]:
        """Calculates total sales and order count per region."""
        results = self.session.query(
            Customer.region.label("region"),
            func.sum(Order.total_amount).label("revenue"),
            func.count(Order.id).label("order_count")
        ).join(Order, Customer.id == Order.customer_id)\
         .filter(Order.status == "COMPLETED")\
         .group_by(Customer.region)\
         .order_by(func.sum(Order.total_amount).desc())\
         .all()

        return [
            {
                "region": row.region,
                "revenue": round(row.revenue, 2),
                "order_count": row.order_count
            }
            for row in results
        ]

    def get_top_selling_products(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Calculates the top-selling products by quantity and revenue."""
        results = self.session.query(
            Product.sku.label("sku"),
            Product.name.label("name"),
            Product.category.label("category"),
            func.sum(OrderItem.quantity).label("units_sold"),
            func.sum(OrderItem.total_price).label("revenue")
        ).join(OrderItem, Product.id == OrderItem.product_id)\
         .join(Order, Order.id == OrderItem.order_id)\
         .filter(Order.status == "COMPLETED")\
         .group_by(Product.sku, Product.name, Product.category)\
         .order_by(func.sum(OrderItem.total_price).desc())\
         .limit(limit)\
         .all()

        return [
            {
                "sku": row.sku,
                "name": row.name,
                "category": row.category,
                "units_sold": int(row.units_sold),
                "revenue": round(row.revenue, 2)
            }
            for row in results
        ]

    def get_customer_retention_metrics(self) -> Dict[str, Any]:
        """Calculates cohort retention / repeat purchase metrics."""
        # Repeat customers: customers who placed >= 2 orders
        subquery = self.session.query(
            Order.customer_id,
            func.count(Order.id).label("order_count")
        ).group_by(Order.customer_id).subquery()

        total_customers = self.session.query(Customer).count()
        
        repeat_customers_count = self.session.query(subquery.c.customer_id)\
            .filter(subquery.c.order_count >= 2)\
            .count()

        retention_rate = (repeat_customers_count / total_customers * 100.0) if total_customers > 0 else 0.0

        return {
            "total_customers": total_customers,
            "repeat_customers": repeat_customers_count,
            "retention_rate_pct": round(retention_rate, 2)
        }

    def get_order_trends(self) -> List[Dict[str, Any]]:
        """Calculates daily order trends (last 30 active days of orders)."""
        # Truncate to date (cast to date)
        # SQLAlchemy supports func.date which is compatible with Postgres and SQLite
        date_label = func.date(Order.order_date).label("date")
        
        results = self.session.query(
            date_label,
            func.count(Order.id).label("order_count"),
            func.sum(Order.total_amount).label("revenue")
        ).filter(Order.status == "COMPLETED")\
         .group_by(date_label)\
         .order_by(date_label)\
         .limit(30)\
         .all()

        return [
            {
                "date": str(row.date),
                "order_count": row.order_count,
                "revenue": round(row.revenue, 2)
            }
            for row in results
        ]
