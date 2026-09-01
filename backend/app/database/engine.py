"""
Database engine and session factory.
Reads DATABASE_URL from environment / .env file with SQLite local fallback.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    # Default to local SQLite file if no postgres configured
    db_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "razorguard.db"))
    os.makedirs(os.path.dirname(db_file), exist_ok=True)
    DATABASE_URL = f"sqlite:///{db_file}"

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=os.getenv("APP_DEBUG", "false").lower() == "true",
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        echo=os.getenv("APP_DEBUG", "false").lower() == "true",
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
