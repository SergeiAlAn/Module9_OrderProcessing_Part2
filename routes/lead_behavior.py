"""HTTP-роуты для модели LeadBehavior."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from models.lead import LeadCRUD
from models.lead_behavior import LeadBehavior, LeadBehaviorCRUD

router = APIRouter(prefix="/lead-behaviors", tags=["lead-behaviors"])


class LeadBehaviorCreate(BaseModel):
    lead_id: int
    time_on_page_seconds: int = 0
    button_clicks: list[Any] = Field(default_factory=list)
    cursor_hotspots: list[Any] = Field(default_factory=list)
    return_count: int = 0
    raw_metrics: dict[str, Any] = Field(default_factory=dict)


class LeadBehaviorUpdate(BaseModel):
    time_on_page_seconds: Optional[int] = None
    button_clicks: Optional[list[Any]] = None
    cursor_hotspots: Optional[list[Any]] = None
    return_count: Optional[int] = None
    raw_metrics: Optional[dict[str, Any]] = None


@router.post("", status_code=status.HTTP_201_CREATED)
def create_behavior(body: LeadBehaviorCreate) -> dict[str, Any]:
    if not LeadCRUD.get_by_id(body.lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    if LeadBehaviorCRUD.get_by_lead_id(body.lead_id):
        raise HTTPException(status_code=409, detail="Behavior already exists for lead")
    behavior = LeadBehavior(**body.model_dump())
    return LeadBehaviorCRUD.create(behavior)


@router.get("")
def list_behaviors(limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
    return LeadBehaviorCRUD.list_all(limit=limit, offset=offset)


@router.get("/{lead_id}")
def get_behavior(lead_id: int) -> dict[str, Any]:
    row = LeadBehaviorCRUD.get_by_lead_id(lead_id)
    if not row:
        raise HTTPException(status_code=404, detail="Behavior not found")
    return row


@router.put("/{lead_id}")
def upsert_behavior(lead_id: int, body: LeadBehaviorUpdate) -> dict[str, Any]:
    if not LeadCRUD.get_by_id(lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    return LeadBehaviorCRUD.upsert(lead_id, body.model_dump(exclude_unset=True))


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_behavior(lead_id: int) -> Response:
    if not LeadBehaviorCRUD.delete(lead_id):
        raise HTTPException(status_code=404, detail="Behavior not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
