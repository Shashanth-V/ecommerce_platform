import time
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from src.utils.logging_config import logger
from src.database.connection import db_manager
from src.api.routes import customers, products, orders, analytics

# Initialize FastAPI App
app = FastAPI(
    title="E-Commerce ETL & Analytics API",
    description="Production-grade FastAPI exposing cleaned e-commerce records and advanced aggregations.",
    version="1.0.0"
)

# CORS middleware config
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware to track request processing latency and log requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    logger.info(
        f"API Request: {request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Duration: {duration:.4f}s"
    )
    return response

# Centralized Exception Handler for SQLAlchemy database issues
@app.exception_handler(SQLAlchemyError)
def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.critical(f"Database error encountered: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "A critical database integrity issue or connection error occurred."}
    )

# Centralized Exception Handler for standard ValueErrors (business rule violations)
@app.exception_handler(ValueError)
def value_error_handler(request: Request, exc: ValueError):
    logger.warning(f"Validation or data parsing error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )

# Root endpoint
@app.get("/")
def read_root():
    return {
        "message": "Welcome to the E-Commerce ETL & Analytics Platform API",
        "documentation": "/docs",
        "status": "HEALTHY"
    }

# Register Routers
app.include_router(customers.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(analytics.router)

# Database schema auto-creation on startup (optional but convenient)
@app.on_event("startup")
def on_startup():
    logger.info("Starting up API application...")
    try:
        db_manager.init_database()
    except Exception as e:
        logger.error(f"Failed to auto-create schema on startup: {e}")
