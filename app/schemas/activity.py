import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ActivityResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    user_username: Optional[str]
    board_id: uuid.UUID
    action: str
    details: Optional[str]
    card_id: Optional[uuid.UUID]
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivityListResponse(BaseModel):
    activities: List[ActivityResponse]
    total: int
    next_cursor: Optional[str]
