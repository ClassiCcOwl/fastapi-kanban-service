import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ChecklistItemCreate(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class ChecklistItemUpdate(BaseModel):
    text: Optional[str] = Field(None, min_length=1, max_length=500)
    checked: Optional[bool] = None


class ChecklistItemResponse(BaseModel):
    id: uuid.UUID
    text: str
    checked: bool
    card_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}
