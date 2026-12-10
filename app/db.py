import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.models import Base


def normalize_database_url(url: str) -> str:
    """Point a plain Postgres URL, as Neon injects it, at the psycopg 3 driver."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


# Serverless invocations share no process, so a pool would only hold
# connections open against Neon's pooler between requests.
engine = create_engine(normalize_database_url(os.environ["DATABASE_URL"]), poolclass=NullPool)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def create_tables():
    Base.metadata.create_all(engine)


def get_session():
    with SessionLocal() as session:
        yield session

