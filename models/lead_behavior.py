"""Модель поведенческих метрик лида и CRUD-операции."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from core.db import get_cursor


@dataclass
class LeadBehavior:
    """Поведение пользователя на странице заявки (связь 1:1 с leads).

    SQL для генерации таблицы::

        CREATE TABLE IF NOT EXISTS lead_behaviors (
            lead_id              INTEGER PRIMARY KEY
                REFERENCES leads(id) ON DELETE CASCADE,
            time_on_page_seconds INTEGER NOT NULL DEFAULT 0,
            button_clicks        JSONB NOT NULL DEFAULT '[]'::jsonb,
            cursor_hotspots      JSONB NOT NULL DEFAULT '[]'::jsonb,
            return_count         INTEGER NOT NULL DEFAULT 0,
            raw_metrics          JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """

    lead_id: int
    time_on_page_seconds: int = 0
    button_clicks: Any = None
    cursor_hotspots: Any = None
    return_count: int = 0
    raw_metrics: Any = None
    updated_at: Optional[str] = None

    CREATE_TABLE_SQL = """
        CREATE TABLE IF NOT EXISTS lead_behaviors (
            lead_id              INTEGER PRIMARY KEY
                REFERENCES leads(id) ON DELETE CASCADE,
            time_on_page_seconds INTEGER NOT NULL DEFAULT 0,
            button_clicks        JSONB NOT NULL DEFAULT '[]'::jsonb,
            cursor_hotspots      JSONB NOT NULL DEFAULT '[]'::jsonb,
            return_count         INTEGER NOT NULL DEFAULT 0,
            raw_metrics          JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """


class LeadBehaviorCRUD:
    """Набор функций управления записями lead_behaviors."""

    @staticmethod
    def create(behavior: LeadBehavior) -> dict[str, Any]:
        import json

        sql = """
            INSERT INTO lead_behaviors (
                lead_id, time_on_page_seconds, button_clicks,
                cursor_hotspots, return_count, raw_metrics
            ) VALUES (
                %(lead_id)s, %(time_on_page_seconds)s,
                %(button_clicks)s::jsonb, %(cursor_hotspots)s::jsonb,
                %(return_count)s, %(raw_metrics)s::jsonb
            )
            RETURNING *;
        """
        payload = {
            "lead_id": behavior.lead_id,
            "time_on_page_seconds": behavior.time_on_page_seconds,
            "button_clicks": json.dumps(behavior.button_clicks or []),
            "cursor_hotspots": json.dumps(behavior.cursor_hotspots or []),
            "return_count": behavior.return_count,
            "raw_metrics": json.dumps(behavior.raw_metrics or {}),
        }
        with get_cursor() as cur:
            cur.execute(sql, payload)
            return dict(cur.fetchone())

    @staticmethod
    def get_by_lead_id(lead_id: int) -> Optional[dict[str, Any]]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                "SELECT * FROM lead_behaviors WHERE lead_id = %s;",
                (lead_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def list_all(limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                """
                SELECT * FROM lead_behaviors
                ORDER BY lead_id DESC
                LIMIT %s OFFSET %s;
                """,
                (limit, offset),
            )
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def upsert(lead_id: int, fields: dict[str, Any]) -> dict[str, Any]:
        import json

        existing = LeadBehaviorCRUD.get_by_lead_id(lead_id)
        button_clicks = fields.get("button_clicks", (existing or {}).get("button_clicks") or [])
        cursor_hotspots = fields.get(
            "cursor_hotspots", (existing or {}).get("cursor_hotspots") or []
        )
        raw_metrics = fields.get("raw_metrics", (existing or {}).get("raw_metrics") or {})
        payload = {
            "lead_id": lead_id,
            "time_on_page_seconds": fields.get(
                "time_on_page_seconds",
                (existing or {}).get("time_on_page_seconds", 0),
            ),
            "button_clicks": json.dumps(button_clicks),
            "cursor_hotspots": json.dumps(cursor_hotspots),
            "return_count": fields.get(
                "return_count", (existing or {}).get("return_count", 0)
            ),
            "raw_metrics": json.dumps(raw_metrics),
        }
        sql = """
            INSERT INTO lead_behaviors (
                lead_id, time_on_page_seconds, button_clicks,
                cursor_hotspots, return_count, raw_metrics
            ) VALUES (
                %(lead_id)s, %(time_on_page_seconds)s,
                %(button_clicks)s::jsonb, %(cursor_hotspots)s::jsonb,
                %(return_count)s, %(raw_metrics)s::jsonb
            )
            ON CONFLICT (lead_id) DO UPDATE SET
                time_on_page_seconds = EXCLUDED.time_on_page_seconds,
                button_clicks = EXCLUDED.button_clicks,
                cursor_hotspots = EXCLUDED.cursor_hotspots,
                return_count = EXCLUDED.return_count,
                raw_metrics = EXCLUDED.raw_metrics,
                updated_at = NOW()
            RETURNING *;
        """
        with get_cursor() as cur:
            cur.execute(sql, payload)
            return dict(cur.fetchone())

    @staticmethod
    def delete(lead_id: int) -> bool:
        with get_cursor() as cur:
            cur.execute(
                "DELETE FROM lead_behaviors WHERE lead_id = %s RETURNING lead_id;",
                (lead_id,),
            )
            return cur.fetchone() is not None
