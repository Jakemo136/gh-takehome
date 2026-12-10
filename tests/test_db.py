import threading

import pytest
from sqlalchemy import inspect

from app.db import create_tables, engine, normalize_database_url
from app.models import Base
from tests.conftest import _reset_schema


@pytest.mark.parametrize(
    ("injected", "used"),
    [
        ("postgresql://u:p@host/db?sslmode=require", "postgresql+psycopg://u:p@host/db?sslmode=require"),
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u@host/db", "postgresql+psycopg://u@host/db"),
    ],
)
def test_a_neon_url_is_pointed_at_the_psycopg_driver(injected, used):
    assert normalize_database_url(injected) == used


def test_concurrent_cold_starts_on_an_empty_database_all_create_the_tables():
    _reset_schema()
    starts = 8
    barrier = threading.Barrier(starts, timeout=4)
    errors = []

    def cold_start():
        barrier.wait()
        try:
            create_tables()
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=cold_start) for _ in range(starts)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=4)

    assert errors == []
    assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)
