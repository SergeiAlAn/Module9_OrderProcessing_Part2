"""Модель заявки (лида) и CRUD-операции."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional

from core.db import get_cursor


@dataclass
class Lead:
    """Заявка «тёплого» клиента.

    SQL для генерации таблицы::

        CREATE TABLE IF NOT EXISTS leads (
            id              SERIAL PRIMARY KEY,
            first_name      VARCHAR(100) NOT NULL,
            last_name       VARCHAR(100) NOT NULL,
            patronymic      VARCHAR(100),
            phone           VARCHAR(50)  NOT NULL,
            email           VARCHAR(255) NOT NULL,
            business_niche  TEXT,
            company_size    VARCHAR(100),
            business_info   TEXT,
            task_type       VARCHAR(255),
            task_volume     TEXT,
            need_volume     TEXT,
            product_interest VARCHAR(255),
            result_deadline VARCHAR(255),
            client_role     VARCHAR(50),
            budget          VARCHAR(100),
            contact_method  VARCHAR(100),
            convenient_time VARCHAR(100),
            comment         TEXT,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """

    first_name: str
    last_name: str
    phone: str
    email: str
    patronymic: Optional[str] = None
    business_niche: Optional[str] = None
    company_size: Optional[str] = None
    business_info: Optional[str] = None
    task_type: Optional[str] = None
    task_volume: Optional[str] = None
    need_volume: Optional[str] = None
    product_interest: Optional[str] = None
    result_deadline: Optional[str] = None
    client_role: Optional[str] = None
    budget: Optional[str] = None
    contact_method: Optional[str] = None
    convenient_time: Optional[str] = None
    comment: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[str] = None

    CREATE_TABLE_SQL = """
        CREATE TABLE IF NOT EXISTS leads (
            id              SERIAL PRIMARY KEY,
            first_name      VARCHAR(100) NOT NULL,
            last_name       VARCHAR(100) NOT NULL,
            patronymic      VARCHAR(100),
            phone           VARCHAR(50)  NOT NULL,
            email           VARCHAR(255) NOT NULL,
            business_niche  TEXT,
            company_size    VARCHAR(100),
            business_info   TEXT,
            task_type       VARCHAR(255),
            task_volume     TEXT,
            need_volume     TEXT,
            product_interest VARCHAR(255),
            result_deadline VARCHAR(255),
            client_role     VARCHAR(50),
            budget          VARCHAR(100),
            contact_method  VARCHAR(100),
            convenient_time VARCHAR(100),
            comment         TEXT,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """


class LeadCRUD:
    """Набор функций управления записями leads."""

    @staticmethod
    def create(lead: Lead) -> dict[str, Any]:
        sql = """
            INSERT INTO leads (
                first_name, last_name, patronymic, phone, email,
                business_niche, company_size, business_info,
                task_type, task_volume, need_volume, product_interest,
                result_deadline, client_role, budget,
                contact_method, convenient_time, comment
            ) VALUES (
                %(first_name)s, %(last_name)s, %(patronymic)s, %(phone)s, %(email)s,
                %(business_niche)s, %(company_size)s, %(business_info)s,
                %(task_type)s, %(task_volume)s, %(need_volume)s, %(product_interest)s,
                %(result_deadline)s, %(client_role)s, %(budget)s,
                %(contact_method)s, %(convenient_time)s, %(comment)s
            )
            RETURNING *;
        """
        payload = asdict(lead)
        payload.pop("id", None)
        payload.pop("created_at", None)
        with get_cursor() as cur:
            cur.execute(sql, payload)
            return dict(cur.fetchone())

    @staticmethod
    def get_by_id(lead_id: int) -> Optional[dict[str, Any]]:
        with get_cursor(commit=False) as cur:
            cur.execute("SELECT * FROM leads WHERE id = %s;", (lead_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def list_all(limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                "SELECT * FROM leads ORDER BY id DESC LIMIT %s OFFSET %s;",
                (limit, offset),
            )
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def update(lead_id: int, fields: dict[str, Any]) -> Optional[dict[str, Any]]:
        allowed = {
            "first_name",
            "last_name",
            "patronymic",
            "phone",
            "email",
            "business_niche",
            "company_size",
            "business_info",
            "task_type",
            "task_volume",
            "need_volume",
            "product_interest",
            "result_deadline",
            "client_role",
            "budget",
            "contact_method",
            "convenient_time",
            "comment",
        }
        data = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not data:
            return LeadCRUD.get_by_id(lead_id)

        sets = ", ".join(f"{k} = %({k})s" for k in data)
        data["id"] = lead_id
        sql = f"UPDATE leads SET {sets} WHERE id = %(id)s RETURNING *;"
        with get_cursor() as cur:
            cur.execute(sql, data)
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def delete(lead_id: int) -> bool:
        with get_cursor() as cur:
            cur.execute("DELETE FROM leads WHERE id = %s RETURNING id;", (lead_id,))
            return cur.fetchone() is not None
