import os

from sqlalchemy import create_engine, func, select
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


# Any fixed bigint works; it only has to match across every process that
# creates tables.
CREATE_TABLES_LOCK_KEY = 7_311_001


def create_tables():
    # Concurrent cold starts on an empty database would otherwise race in
    # CREATE TABLE and one fails on pg_type's unique index. The lock is
    # held until this transaction commits, so a waiter sees the tables.
    with engine.begin() as connection:
        connection.execute(select(func.pg_advisory_xact_lock(CREATE_TABLES_LOCK_KEY)))
        Base.metadata.create_all(connection)


def get_session():
    with SessionLocal() as session:
        yield session

