"""Модель админ-конфига (singleton) и CRUD-операции."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional

from core.db import get_cursor


@dataclass
class AdminConfig:
    """Единственная строка настроек для динамического UI фронтенда.

    В таблице всегда одна запись: admin_config.id = 1.
    Услуги — элементы массива services (JSONB), у каждого свой id внутри JSON.

    SQL для генерации таблицы::

        CREATE TABLE IF NOT EXISTS admin_config (
            id          INTEGER PRIMARY KEY CHECK (id = 1),
            services    JSONB NOT NULL DEFAULT '[]'::jsonb,
            budget_min  VARCHAR(100) NOT NULL DEFAULT '0',
            budget_max  VARCHAR(100) NOT NULL DEFAULT '1000000',
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """

    services: Any = None
    budget_min: str = "0"
    budget_max: str = "1000000"
    id: int = 1
    updated_at: Optional[str] = None

    CREATE_TABLE_SQL = """
        CREATE TABLE IF NOT EXISTS admin_config (
            id          INTEGER PRIMARY KEY CHECK (id = 1),
            services    JSONB NOT NULL DEFAULT '[]'::jsonb,
            budget_min  VARCHAR(100) NOT NULL DEFAULT '0',
            budget_max  VARCHAR(100) NOT NULL DEFAULT '1000000',
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """


def _as_services_list(raw: Any) -> list[Any]:
    """Надёжно приводит services из БД к list."""
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = json.loads(raw) if raw.strip() else []
    if isinstance(raw, dict):
        # ошибочно сохранили один объект вместо массива
        return [raw]
    if isinstance(raw, list):
        return list(raw)
    return []


def _normalize_services(services: list[Any]) -> list[dict[str, Any]]:
    """Список объектов услуг с уникальными id (сохраняет уже заданные id)."""
    prepared: list[dict[str, Any]] = []
    for item in services:
        if isinstance(item, str):
            prepared.append({"name": item})
        elif isinstance(item, dict):
            prepared.append(dict(item))
        else:
            continue

    used: set[int] = set()
    result: list[dict[str, Any]] = []
    next_id = 1

    def _take_id(candidate: Any) -> int:
        nonlocal next_id
        if isinstance(candidate, int) and candidate > 0 and candidate not in used:
            return candidate
        if isinstance(candidate, str) and candidate.isdigit():
            value = int(candidate)
            if value > 0 and value not in used:
                return value
        while next_id in used:
            next_id += 1
        value = next_id
        next_id += 1
        return value

    for item in prepared:
        sid = _take_id(item.get("id"))
        used.add(sid)
        item["id"] = sid
        if not item.get("name"):
            item["name"] = f"service-{sid}"
        # Диапазон цен услуги (для ползунка бюджета на фронте)
        item["price_min"] = str(item.get("price_min", item.get("budget_min", "0")))
        item["price_max"] = str(item.get("price_max", item.get("budget_max", "100000")))
        result.append(item)
    return result


class AdminConfigCRUD:
    """CRUD для единственной записи admin_config (id = 1)."""

    @staticmethod
    def get() -> Optional[dict[str, Any]]:
        with get_cursor(commit=False) as cur:
            cur.execute("SELECT * FROM admin_config WHERE id = 1;")
            row = cur.fetchone()
            if not row:
                return None
            data = dict(row)
            data["services"] = _normalize_services(_as_services_list(data.get("services")))
            return data

    @staticmethod
    def _save(
        services: list[dict[str, Any]],
        budget_min: str,
        budget_max: str,
    ) -> dict[str, Any]:
        payload = {
            "services": json.dumps(services, ensure_ascii=False),
            "budget_min": budget_min,
            "budget_max": budget_max,
        }
        sql = """
            INSERT INTO admin_config (id, services, budget_min, budget_max)
            VALUES (1, %(services)s::jsonb, %(budget_min)s, %(budget_max)s)
            ON CONFLICT (id) DO UPDATE SET
                services = EXCLUDED.services,
                budget_min = EXCLUDED.budget_min,
                budget_max = EXCLUDED.budget_max,
                updated_at = NOW()
            RETURNING *;
        """
        with get_cursor() as cur:
            cur.execute(sql, payload)
            row = dict(cur.fetchone())
            row["services"] = _normalize_services(_as_services_list(row.get("services")))
            return row

    @staticmethod
    def upsert(
        services: Any | None = None,
        budget_min: str | None = None,
        budget_max: str | None = None,
    ) -> dict[str, Any]:
        current = AdminConfigCRUD.get() or {
            "services": [],
            "budget_min": "0",
            "budget_max": "1000000",
        }
        services_value = (
            _normalize_services(_as_services_list(services))
            if services is not None
            else _as_services_list(current.get("services"))
        )
        return AdminConfigCRUD._save(
            services=services_value,
            budget_min=budget_min
            if budget_min is not None
            else str(current.get("budget_min", "0")),
            budget_max=budget_max
            if budget_max is not None
            else str(current.get("budget_max", "1000000")),
        )

    @staticmethod
    def add_service(service: dict[str, Any]) -> dict[str, Any]:
        """Добавляет услугу в массив services (не трогает уже существующие)."""
        current = AdminConfigCRUD.get() or {
            "services": [],
            "budget_min": "0",
            "budget_max": "1000000",
        }
        services = _normalize_services(_as_services_list(current.get("services")))
        max_id = max((int(s["id"]) for s in services), default=0)

        new_item = {k: v for k, v in dict(service).items() if k != "id"}
        new_item["id"] = max_id + 1
        if not new_item.get("name"):
            new_item["name"] = f"service-{new_item['id']}"

        services.append(new_item)
        config = AdminConfigCRUD._save(
            services=services,
            budget_min=str(current.get("budget_min", "0")),
            budget_max=str(current.get("budget_max", "1000000")),
        )
        return {
            "added_service": new_item,
            "services_count": len(config["services"]),
            "config": config,
        }

    @staticmethod
    def delete() -> bool:
        """Сбрасывает services/бюджет; строка admin_config id=1 остаётся."""
        with get_cursor() as cur:
            cur.execute(
                """
                UPDATE admin_config
                SET services = '[]'::jsonb,
                    budget_min = '0',
                    budget_max = '1000000',
                    updated_at = NOW()
                WHERE id = 1
                RETURNING id;
                """
            )
            return cur.fetchone() is not None
