import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.card import PriorityEnum


class CardCreate(BaseModel):
    column_id: uuid.UUID
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[PriorityEnum] = PriorityEnum.medium
    due_date: Optional[datetime] = None


class CardUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[PriorityEnum] = None
    due_date: Optional[datetime] = None


class CardMove(BaseModel):
    new_column_id: uuid.UUID
    new_index: int = Field(ge=0, description="0-based index in the target column")


class CardAssignmentRequest(BaseModel):
    user_id: uuid.UUID


class CardResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    position: str
    column_id: uuid.UUID
    priority: PriorityEnum
    due_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    model_config = {"from_attributes": True}


class CardDetailResponse(CardResponse):
    assignees: Optional[List[dict]] = None
    comments: Optional[List[dict]] = None
    labels: Optional[List[dict]] = None
    checklist_items: Optional[List[dict]] = None


class CardListResponse(BaseModel):
    cards: List[CardResponse]
    total: int


class CardAssignmentResponse(BaseModel):
    card_id: uuid.UUID
    user_id: uuid.UUID
    user_username: Optional[str]
    user_email: Optional[str]

    model_config = {"from_attributes": True}
