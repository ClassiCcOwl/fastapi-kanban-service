import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models import (
    Activity,
    Board,
    Card,
    CardAssignment,
    ChecklistItem,
    Column,
    Comment,
    Label,
    OrgMember,
    Project,
    User,
)
from app.repositories.board_repo import BoardRepository
from app.repositories.card_assignment_repo import CardAssignmentRepository
from app.repositories.card_repo import CardRepository
from app.repositories.column_repo import ColumnRepository
from app.repositories.comment_repo import CommentRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.user_repo import UserRepository
from app.services.activity_service import ActivityService


class StatsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.card_repo = CardRepository(session)
        self.column_repo = ColumnRepository(session)
        self.board_repo = BoardRepository(session)
        self.project_repo = ProjectRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.activity_service = ActivityService(session)
        self.user_repo = UserRepository(session)
        self.card_assignment_repo = CardAssignmentRepository(session)
        self.comment_repo = CommentRepository(session)

    async def get_board_stats(self, board_id: uuid.UUID, user: User) -> Dict[str, Any]:
        """Get comprehensive stats for a board"""
        # Check if user has access to this board
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Get all cards in the board
        cards = await self.card_repo.get_by_board_id(board_id)
        total_cards = len(cards)

        # Count by priority
        priority_counts = defaultdict(int)
        for card in cards:
            priority_counts[card.priority.value] += 1

        # Count by status (using column names as status)
        column_stats = defaultdict(int)
        for card in cards:
            column_stats[card.column.name] += 1

        # Count overdue tasks
        now = datetime.now(timezone.utc)
        overdue_count = sum(
            1 for card in cards if card.due_date and card.due_date < now
        )

        # Count tasks due today
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow_start = today_start + timedelta(days=1)
        due_today = sum(
            1
            for card in cards
            if card.due_date and today_start <= card.due_date < tomorrow_start
        )

        # Get assignee stats
        assignee_counts = defaultdict(int)
        for card in cards:
            assignee_counts[len(card.assignments)] += 1

        return {
            "total_cards": total_cards,
            "priority_distribution": dict(priority_counts),
            "column_distribution": dict(column_stats),
            "overdue_count": overdue_count,
            "due_today": due_today,
            "average_assignees_per_card": sum(assignee_counts.keys()) / total_cards
            if total_cards > 0
            else 0,
            "card_count_by_assignee_count": dict(assignee_counts),
        }

    async def get_board_activity_stats(
        self, board_id: uuid.UUID, user: User, days: int = 7
    ) -> Dict[str, Any]:
        """Get activity statistics for a board"""
        # Check access
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Get activities in date range
        activities = await self.activity_service.get_activities_by_days_period(
            board_id, days
        )
        # Group by day
        daily_counts = defaultdict(int)
        action_counts = defaultdict(int)

        for activity in activities:
            date_key = activity.created_at.date().isoformat()
            daily_counts[date_key] += 1
            action_counts[activity.action] += 1

        return {
            "total_activities": len(activities),
            "daily_activity": dict(daily_counts),
            "action_distribution": dict(action_counts),
            "most_active_day": max(daily_counts.items(), key=lambda x: x[1])[0]
            if daily_counts
            else None,
            "period_days": days,
        }

    async def get_org_stats(self, org_id: uuid.UUID, user: User) -> Dict[str, Any]:
        """Get organization-level statistics"""
        # Check if user is a member
        member_result = await self.org_repo.get_org_member(org_id, user.id)
        if not member_result:
            raise PermissionDenied("You are not a member of this organization")

        # Get all projects in org

        projects_list = await self.project_repo.get_by_org_with_board(org_id=org_id)
        total_projects = len(projects_list)

        # Get all boards across projects
        total_boards = 0
        total_members_result = await self.org_repo.get_org_members(org_id=org_id)
        total_members = len(total_members_result)

        for project in projects_list:
            total_boards += len(project.boards)
        return {
            "total_projects": total_projects,
            "total_boards": total_boards,
            "total_members": total_members,
            "org_id": org_id,
        }

    async def get_member_stats(
        self, org_id: uuid.UUID, user: User
    ) -> List[Dict[str, Any]]:
        """Get statistics for each member in an organization"""
        # Check if user is a member
        member_result = await self.org_repo.get_org_member(org_id, user.id)
        if not member_result:
            raise PermissionDenied("You are not a member of this organization")

        # Get all members
        members = await self.org_repo.get_org_members(org_id=org_id)

        stats = []
        for m in members:
            # Get user details
            user_obj = m.user
            if not user_obj:
                continue

            # Count cards assigned to this user
            card_result = await self.card_assignment_repo.get_by_user(m.user_id)
            card_count = len(card_result)

            # Count comments by this user
            comment_result = await self.comment_repo.get_by_author(m.user_id)
            comment_count = len(comment_result)

            stats.append(
                {
                    "user_id": m.user_id,
                    "username": user_obj.username,
                    "full_name": user_obj.full_name,
                    "role": m.role.value,
                    "joined_at": m.joined_at.isoformat() if m.joined_at else None,
                    "card_count": card_count,
                    "comment_count": comment_count,
                    "last_active": user_obj.last_login.isoformat()
                    if user_obj.last_login
                    else None,
                }
            )

        return stats

    async def get_card_stats(self, card_id: uuid.UUID, user: User) -> Dict[str, Any]:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        column = await self.column_repo.get(card.column_id)
        if not column:
            raise NotFoundException("Column not found")

        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")

        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.session.execute(
            select(OrgMember).where(
                OrgMember.user_id == user.id, OrgMember.org_id == project.org_id
            )
        )
        if not member.scalars().first():
            raise PermissionDenied("You are not a member of this organization")

        assignments = await self.session.execute(
            select(CardAssignment).where(CardAssignment.card_id == card_id)
        )
        comments = await self.session.execute(
            select(Comment).where(
                Comment.card_id == card_id, Comment.deleted_at.is_(None)
            )
        )
        labels = await self.session.execute(
            select(Label).where(Label.card_id == card_id)
        )
        checklist = await self.session.execute(
            select(ChecklistItem).where(ChecklistItem.card_id == card_id)
        )

        return {
            "card_id": card_id,
            "title": card.title,
            "priority": card.priority.value if card.priority else None,
            "due_date": card.due_date.isoformat() if card.due_date else None,
            "assignment_count": len(assignments.scalars().all()),
            "comment_count": len(comments.scalars().all()),
            "label_count": len(labels.scalars().all()),
            "checklist_count": len(checklist.scalars().all()),
        }

    async def get_user_stats(self, user_id: uuid.UUID, user: User) -> Dict[str, Any]:
        if user_id != user.id:
            raise PermissionDenied("You can only view your own stats")

        cards = await self.session.execute(
            select(CardAssignment).where(CardAssignment.user_id == user_id)
        )
        comments = await self.session.execute(
            select(Comment).where(
                Comment.author_id == user_id, Comment.deleted_at.is_(None)
            )
        )
        activities = await self.session.execute(
            select(Activity).where(Activity.user_id == user_id)
        )

        return {
            "user_id": user_id,
            "assigned_cards": len(cards.scalars().all()),
            "comments_created": len(comments.scalars().all()),
            "activities": len(activities.scalars().all()),
        }

    async def get_org_activity_summary(
        self, org_id: uuid.UUID, user: User, days: int = 7
    ) -> Dict[str, Any]:
        member = await self.session.execute(
            select(OrgMember).where(
                OrgMember.org_id == org_id, OrgMember.user_id == user.id
            )
        )
        if not member.scalars().first():
            raise PermissionDenied("You are not a member of this organization")

        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        activities = await self.session.execute(
            select(Activity)
            .join(Board, Activity.board_id == Board.id)
            .join(Project, Board.project_id == Project.id)
            .where(Project.org_id == org_id, Activity.created_at >= cutoff_date)
        )

        daily_counts: Dict[str, int] = defaultdict(int)
        action_counts: Dict[str, int] = defaultdict(int)
        for activity in activities.scalars().all():
            daily_counts[activity.created_at.date().isoformat()] += 1
            action_counts[activity.action] += 1

        return {
            "org_id": org_id,
            "days": days,
            "total_activities": sum(daily_counts.values()),
            "daily_activity": dict(daily_counts),
            "action_distribution": dict(action_counts),
        }
