import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    project_id: uuid.UUID


class BoardUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)


class BoardResponse(BaseModel):
    id: uuid.UUID
    name: str
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    model_config = {"from_attributes": True}


class BoardDetailResponse(BoardResponse):
    id: uuid.UUID
    name: str
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]


class BoardListResponse(BaseModel):
    boards: List[BoardResponse]
    total: int
