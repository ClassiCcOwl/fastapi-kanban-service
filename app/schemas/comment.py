import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    card_id: uuid.UUID
    text: str = Field(min_length=1, max_length=10000)


class CommentUpdate(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class CommentResponse(BaseModel):
    id: uuid.UUID
    text: str
    author_id: uuid.UUID
    author_username: Optional[str]
    author_email: Optional[str]
    card_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    model_config = {"from_attributes": True}


class CommentListResponse(BaseModel):
    comments: List[CommentResponse]
    total: int
