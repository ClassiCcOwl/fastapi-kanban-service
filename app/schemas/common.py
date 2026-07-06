from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: Optional[int] = None
    limit: Optional[int] = None
    next_cursor: Optional[str] = None
    has_more: Optional[bool] = None


class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str
    status_code: int
    errors: Optional[List[dict]] = None
