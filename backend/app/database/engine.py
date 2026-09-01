"""
Database engine and session factory.
Reads DATABASE_URL from environment / .env file with automatic local SQLite fallback
if PostgreSQL is not running.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
db_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "razorguard.db"))
os.makedirs(os.path.dirname(db_file), exist_ok=True)
sqlite_url = f"sqlite:///{db_file}"

if not DATABASE_URL:
    DATABASE_URL = sqlite_url

engine = None
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=os.getenv("APP_DEBUG", "false").lower() == "true",
    )
else:
    try:
        # Test connection to PostgreSQL; fallback to SQLite if connection fails
        temp_engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 2},
        )
        with temp_engine.connect() as conn:
            pass
        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            echo=os.getenv("APP_DEBUG", "false").lower() == "true",
        )
    except Exception as e:
        print(f"[!] PostgreSQL not reachable ({e}). Falling back gracefully to SQLite: {sqlite_url}")
        DATABASE_URL = sqlite_url
        engine = create_engine(
            sqlite_url,
            connect_args={"check_same_thread": False},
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
