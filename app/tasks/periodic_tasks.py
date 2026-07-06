import asyncio
from datetime import datetime, timedelta, timezone

from celery import shared_task
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.core.database import AsyncSessionLocal
from app.models.card import Card
from app.models.card_assignment import CardAssignment
from app.tasks.email_tasks import send_email


@shared_task
def check_due_dates():
    async def _run() -> None:
        now = datetime.now(tz=timezone.utc)
        soon = now + timedelta(hours=24)

        stmt = (
            select(Card)
            .where(
                Card.due_date >= now,
                Card.due_date <= soon,
                Card.deleted_at.is_(None),
            )
            .options(selectinload(Card.assignments).selectinload(CardAssignment.user))
        )

        async with AsyncSessionLocal() as session:
            result = await session.execute(stmt)
            cards = result.scalars().all()

            for card in cards:
                for assignment in card.assignments:
                    user = assignment.user
                    if not user:
                        continue
                    send_email.delay(
                        [user.email],
                        f"Reminder: Card '{card.title}' due soon",
                        f"The card '{card.title}' is due on {card.due_date.isoformat()}. Please review.",
                    )

    asyncio.run(_run())
