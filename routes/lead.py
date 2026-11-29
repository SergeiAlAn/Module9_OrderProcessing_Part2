"""HTTP-роуты для модели Lead."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from models.lead import Lead, LeadCRUD

router = APIRouter(prefix="/leads", tags=["leads"])


class LeadCreate(BaseModel):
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
    client_role: Optional[str] = Field(
        default=None, description="employee | manager"
    )
    budget: Optional[str] = None
    contact_method: Optional[str] = None
    convenient_time: Optional[str] = None
    comment: Optional[str] = None


class LeadUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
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


@router.post("", status_code=status.HTTP_201_CREATED)
def create_lead(body: LeadCreate) -> dict[str, Any]:
    lead = Lead(**body.model_dump())
    return LeadCRUD.create(lead)


@router.get("")
def list_leads(limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
    return LeadCRUD.list_all(limit=limit, offset=offset)


@router.get("/{lead_id}")
def get_lead(lead_id: int) -> dict[str, Any]:
    row = LeadCRUD.get_by_id(lead_id)
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    return row


@router.patch("/{lead_id}")
def update_lead(lead_id: int, body: LeadUpdate) -> dict[str, Any]:
    row = LeadCRUD.update(lead_id, body.model_dump(exclude_unset=True))
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    return row


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: int) -> Response:
    if not LeadCRUD.delete(lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
