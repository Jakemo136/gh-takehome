import pytest

from app.db import normalize_database_url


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
