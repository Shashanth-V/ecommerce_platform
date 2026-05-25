import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure project root is in the path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.database.models import Base
from src.database.connection import DatabaseManager

@pytest.fixture(scope="session")
def test_db_manager():
    """Provides a DatabaseManager bound to an in-memory SQLite database."""
    # Using SQLite in-memory for fast unit/integration testing
    manager = DatabaseManager(db_url="sqlite:///:memory:")
    manager.init_database()
    yield manager
    manager.drop_database()

@pytest.fixture(scope="function")
def db_session(test_db_manager):
    """Provides a fresh transactional database session for each test function."""
    connection = test_db_manager.engine.connect()
    transaction = connection.begin()
    
    # Create session bound to the active transaction
    Session = sessionmaker(bind=connection)
    session = Session()

    yield session

    session.close()
    transaction.rollback()
    connection.close()
