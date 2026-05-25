from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from src.config.config import db_settings
from src.database.models import Base
from src.utils.logging_config import logger

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforces foreign key constraints for SQLite connections during testing."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    cursor.close()

class DatabaseManager:
    """Manages connection pools, sessions, and table initialization."""

    def __init__(self, db_url: str = None, echo: bool = False):
        self.db_url = db_url or db_settings.connection_url
        # If SQLite in-memory, we configure different pool limits
        if self.db_url.startswith("sqlite"):
            self.engine = create_engine(self.db_url, echo=echo, connect_args={"check_same_thread": False})
        else:
            self.engine = create_engine(
                self.db_url,
                echo=echo,
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600,
                pool_pre_ping=True
            )
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

    def init_database(self) -> None:
        """Initializes tables in the database."""
        logger.info(f"Initializing database schema on {self.db_url.split('@')[-1] if '@' in self.db_url else self.db_url}")
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Successfully created all database tables")
        except Exception as e:
            logger.critical(f"Failed to initialize database: {e}")
            raise e

    def drop_database(self) -> None:
        """Drops all tables in the database (useful for testing)."""
        logger.warning("Dropping all database tables...")
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.info("Successfully dropped all database tables")
        except Exception as e:
            logger.error(f"Failed to drop database tables: {e}")
            raise e

    @contextmanager
    def session_scope(self) -> Session:
        """Provide a transactional scope around a series of operations."""
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Transaction failed, transaction rolled back: {e}")
            raise e
        finally:
            session.close()

# Pre-initialized manager for production/app use
db_manager = DatabaseManager()

def get_db():
    """Provides a centralized session generator for FastAPI routers."""
    with db_manager.session_scope() as session:
        yield session
