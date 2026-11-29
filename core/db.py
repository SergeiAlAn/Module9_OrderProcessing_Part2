"""Драйвер подключения к PostgreSQL (параметры из окружения / docker-compose)."""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from typing import Iterator

import psycopg2
import psycopg2.extras

# Чтобы JSONB приходил как list/dict, а не как str
psycopg2.extras.register_default_json(loads=json.loads, globally=True)
psycopg2.extras.register_default_jsonb(loads=json.loads, globally=True)


def _dsn() -> dict:
    return {
        "host": os.getenv("POSTGRES_HOST", "postgres"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "user": os.getenv("POSTGRES_USER", "order_admin"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
        "dbname": os.getenv("POSTGRES_DB", "order_processing"),
    }


def get_connection():
    """Открывает новое соединение с PostgreSQL."""
    return psycopg2.connect(**_dsn())


@contextmanager
def get_cursor(commit: bool = True) -> Iterator[psycopg2.extras.RealDictCursor]:
    """Контекстный менеджер: курсор RealDictCursor + commit/rollback."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            yield cur
            if commit:
                conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database() -> None:
    """Создаёт таблицы по SQL из моделей (идемпотентно)."""
    from models.admin_config import AdminConfig
    from models.lead import Lead
    from models.lead_behavior import LeadBehavior

    statements = [
        Lead.CREATE_TABLE_SQL,
        LeadBehavior.CREATE_TABLE_SQL,
        AdminConfig.CREATE_TABLE_SQL,
    ]
    with get_cursor() as cur:
        for sql in statements:
            cur.execute(sql)
        cur.execute(
            """
            INSERT INTO admin_config (id, services, budget_min, budget_max)
            VALUES (1, '[]'::jsonb, '0', '1000000')
            ON CONFLICT (id) DO NOTHING
            """
        )
