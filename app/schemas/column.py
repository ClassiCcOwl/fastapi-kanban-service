import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ColumnCreate(BaseModel):
    board_id: uuid.UUID
    name: str = Field(min_length=1, max_length=255)


class ColumnUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)


class ColumnMove(BaseModel):
    new_index: int  # 0-based position
    board_id: Optional[str] = None  # For moving to a different board


class ColumnResponse(BaseModel):
    id: uuid.UUID
    name: str
    position: str
    board_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ColumnListResponse(BaseModel):
    columns: List[ColumnResponse]
    total: int
