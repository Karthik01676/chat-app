from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# For now: a local file. On AWS this will become a PostgreSQL address.
DATABASE_URL = "sqlite:///./chat.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()
