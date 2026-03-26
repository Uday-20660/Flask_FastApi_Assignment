from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import os

# Use SQLite for local development if PostgreSQL is not available
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'sqlite:///./customer.db'  # Fallback to SQLite for local development
)

print(f"DEBUG: Using DATABASE_URL: {DATABASE_URL}")  # Debug line

# Create engine with connection pooling
if DATABASE_URL.startswith('sqlite'):
    # SQLite specific configuration
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    # PostgreSQL configuration
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    """Get a database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database - create all tables"""
    from models.customer import Base
    Base.metadata.create_all(bind=engine)
