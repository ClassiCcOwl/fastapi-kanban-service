import uuid
from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel


class BoardStatsResponse(BaseModel):
    total_cards: int
    priority_distribution: Dict[str, int]
    column_distribution: Dict[str, int]
    overdue_count: int
    due_today: int
    average_assignees_per_card: float
    card_count_by_assignee_count: Dict[int, int]


class ActivityStatsResponse(BaseModel):
    total_activities: int
    daily_activity: Dict[str, int]
    action_distribution: Dict[str, int]
    most_active_day: Optional[str]
    period_days: int


class OrganizationStatsResponse(BaseModel):
    total_projects: int
    total_boards: int
    total_members: int
    org_id: uuid.UUID


class MemberStatsResponse(BaseModel):
    user_id: uuid.UUID
    username: str
    full_name: Optional[str]
    role: str
    joined_at: Optional[datetime]
    card_count: int
    comment_count: int
    last_active: Optional[datetime]
