"""HTTP-роуты для модели AdminConfig (singleton)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from models.admin_config import AdminConfigCRUD

router = APIRouter(prefix="/admin-config", tags=["admin-config"])


class AdminConfigUpdate(BaseModel):
    services: Optional[list[Any]] = Field(
        default=None,
        description=(
            "Полная ЗАМЕНА списка услуг. "
            "Элемент: {name, price_min, price_max}. "
            "Чтобы добавить одну услугу — POST /api/admin-config/services."
        ),
    )
    budget_min: Optional[str] = None
    budget_max: Optional[str] = None


class ServiceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price_min: str = Field(default="0", description="Мин. цена услуги")
    price_max: str = Field(default="100000", description="Макс. цена услуги")


@router.get("")
def get_admin_config() -> dict[str, Any]:
    """Единственная строка конфига (всегда id=1). Услуги — в поле services."""
    row = AdminConfigCRUD.get()
    if not row:
        raise HTTPException(status_code=404, detail="Admin config not found")
    return row


@router.put("")
def upsert_admin_config(body: AdminConfigUpdate) -> dict[str, Any]:
    """Обновить бюджет и/или полностью заменить services."""
    return AdminConfigCRUD.upsert(**body.model_dump(exclude_unset=True))


@router.post("/services")
def add_service(body: ServiceCreate) -> dict[str, Any]:
    """Добавить услугу с собственным диапазоном цен."""
    return AdminConfigCRUD.add_service(body.model_dump(exclude_none=True))


@router.get("/services")
def list_services() -> list[dict[str, Any]]:
    """Список услуг (для ДЗ / фронта)."""
    row = AdminConfigCRUD.get()
    if not row:
        raise HTTPException(status_code=404, detail="Admin config not found")
    return list(row.get("services") or [])


@router.post("/services/seed-demo")
def seed_demo_services() -> dict[str, Any]:
    """Засеять 3 демо-услуги ДЗ с разными диапазонами цен."""
    demo = [
        {"name": "Полировка", "price_min": "5000", "price_max": "25000"},
        {"name": "Химчистка", "price_min": "3000", "price_max": "15000"},
        {"name": "Керамика", "price_min": "20000", "price_max": "80000"},
    ]
    return AdminConfigCRUD.upsert(
        services=demo,
        budget_min="3000",
        budget_max="80000",
    )


@router.delete("")
def reset_admin_config() -> dict[str, Any]:
    """Сбросить services и бюджет к default."""
    AdminConfigCRUD.delete()
    row = AdminConfigCRUD.get()
    if not row:
        raise HTTPException(status_code=404, detail="Admin config not found")
    return row
