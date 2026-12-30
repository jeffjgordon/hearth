from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings

# Force the connection string to use the psycopg2 driver explicitly
raw_url = getattr(settings, "DATABASE_URL", None) or "postgresql://hearth_admin:hearth_secret_pass@db:5432/hearth_db"
if "postgresql://" in raw_url and "+psycopg2" not in raw_url:
    DATABASE_URL = raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
elif "postgres://" in raw_url and "+psycopg2" not in raw_url:
    DATABASE_URL = raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
else:
    DATABASE_URL = raw_url

# Create the database engine (using the normalized DATABASE_URL variable!)
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True  # Automatically recycle connections
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for ORM Models
class Base(DeclarativeBase):
    pass

# Dependency for FastAPI endpoints
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
