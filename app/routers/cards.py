import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.card import (
    CardAssignmentRequest,
    CardAssignmentResponse,
    CardCreate,
    CardDetailResponse,
    CardMove,
    CardResponse,
    CardUpdate,
)
from app.schemas.checklist import (
    ChecklistItemCreate,
    ChecklistItemResponse,
    ChecklistItemUpdate,
)
from app.schemas.common import MessageResponse
from app.schemas.label import LabelCreate, LabelResponse
from app.services.card_service import CardService

router = APIRouter(prefix="/cards", tags=["Cards"])


@router.post("", response_model=CardResponse)
async def create_card(
    card_data: CardCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new card within a column.
    """
    service = CardService(session)
    return await service.create_card(
        column_id=card_data.column_id,
        title=card_data.title,
        user=current_user,
        description=card_data.description,
        priority=card_data.priority,
        due_date=card_data.due_date,
    )


@router.get("/{card_id}", response_model=CardDetailResponse)
async def get_card(
    card_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get card by ID with all details.
    """
    service = CardService(session)
    return await service.get_card(card_id, current_user)


@router.get("/columns/{column_id}", response_model=List[CardDetailResponse])
async def get_column_cards(
    column_id: uuid.UUID,
    include_deleted: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all cards in a column.
    """
    service = CardService(session)
    return await service.get_column_cards(column_id, current_user, include_deleted)


@router.put("/{card_id}", response_model=CardResponse)
async def update_card(
    card_id: uuid.UUID,
    card_data: CardUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update card details.
    """
    service = CardService(session)
    return await service.update_card(
        card_id=card_id,
        user=current_user,
        title=card_data.title,
        description=card_data.description,
        priority=card_data.priority,
        due_date=card_data.due_date,
    )


@router.post("/{card_id}/move", response_model=CardResponse)
async def move_card(
    card_id: uuid.UUID,
    move_data: CardMove,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Move a card to a new column and position.
    """
    service = CardService(session)
    return await service.move_card_by_index(
        card_id=card_id,
        new_column_id=move_data.new_column_id,
        new_index=move_data.new_index,
        user=current_user,
    )


@router.delete("/{card_id}", response_model=MessageResponse)
async def delete_card(
    card_id: uuid.UUID,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a card (soft delete by default, permanent if specified).
    """
    service = CardService(session)
    await service.delete_card(card_id, current_user, permanent)
    return {"message": "Card deleted successfully"}


@router.post("/{card_id}/restore", response_model=MessageResponse)
async def restore_card(
    card_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted card.
    """
    service = CardService(session)
    await service.restore_card(card_id, current_user)
    return {"message": "Card restored successfully"}


# Assignment endpoints
@router.post("/{card_id}/assign", response_model=MessageResponse)
async def assign_user_to_card(
    card_id: uuid.UUID,
    assignment_data: CardAssignmentRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Assign a user to a card.
    """
    service = CardService(session)
    await service.assign_user(
        card_id=card_id, user_id=assignment_data.user_id, assigner=current_user
    )
    return {"message": "User assigned successfully"}


@router.delete("/{card_id}/assign/{user_id}", response_model=MessageResponse)
async def unassign_user_from_card(
    card_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Unassign a user from a card.
    """
    service = CardService(session)
    await service.unassign_user(card_id=card_id, user_id=user_id, user=current_user)
    return {"message": "User unassigned successfully"}


@router.get("/{card_id}/assignments", response_model=List[CardAssignmentResponse])
async def get_card_assignments(
    card_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all assignments for a card.
    """
    service = CardService(session)
    return await service.get_card_assignments(card_id, current_user)


# Label endpoints
@router.post("/{card_id}/labels", response_model=LabelResponse)
async def add_label_to_card(
    card_id: uuid.UUID,
    label_data: LabelCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Add a label to a card.
    """
    service = CardService(session)
    return await service.add_label(
        card_id=card_id, name=label_data.name, color=label_data.color, user=current_user
    )


@router.delete("/{card_id}/labels/{label_id}", response_model=MessageResponse)
async def remove_label_from_card(
    card_id: uuid.UUID,
    label_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Remove a label from a card.
    """
    service = CardService(session)
    await service.remove_label(card_id, label_id, current_user)
    return {"message": "Label removed successfully"}


# Checklist endpoints
@router.post("/{card_id}/checklist", response_model=ChecklistItemResponse)
async def add_checklist_item(
    card_id: uuid.UUID,
    checklist_data: ChecklistItemCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Add a checklist item to a card.
    """
    service = CardService(session)
    return await service.add_checklist_item(
        card_id=card_id,
        text=checklist_data.text,
        user=current_user,
    )


@router.put("/{card_id}/checklist/{item_id}", response_model=ChecklistItemResponse)
async def update_checklist_item(
    card_id: uuid.UUID,
    item_id: uuid.UUID,
    checklist_data: ChecklistItemUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update a checklist item.
    """
    service = CardService(session)
    return await service.update_checklist_item(
        card_id=card_id,
        item_id=item_id,
        text=checklist_data.text,
        checked=checklist_data.checked,
        user=current_user,
    )


@router.delete("/{card_id}/checklist/{item_id}", response_model=MessageResponse)
async def delete_checklist_item(
    card_id: uuid.UUID,
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a checklist item.
    """
    service = CardService(session)
    await service.delete_checklist_item(card_id, item_id, current_user)
    return {"message": "Checklist item deleted successfully"}
