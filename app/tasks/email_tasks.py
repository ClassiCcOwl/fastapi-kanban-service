import asyncio
from typing import List

from celery import shared_task
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import NameEmail

from app.core.config import settings

mail_config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=settings.USE_CREDENTIALS,
    VALIDATE_CERTS=settings.VALIDATE_CERTS,
)


mail = FastMail(config=mail_config)


@shared_task(bind=True, max_retries=3)
def send_email(
    self, to_emails: List[NameEmail], subject: str, body: str, html: str | None = None
):
    try:
        message = MessageSchema(
            subject=subject,
            recipients=to_emails,
            body=html if html else body,
            subtype=MessageType.html if html else MessageType.plain,
        )
        asyncio.run(mail.send_message(message))
    except Exception as e:
        self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3, queue="high")
def send_invite_email(
    self, to_email: NameEmail, org_name: str, token: str, inviter_name: str
):
    try:
        subject = f"You're invited to join {org_name}"
        body = f"Hi,\n\n{inviter_name} has invited you to join the organization '{org_name}'.\n"
        body += f"Click the link below to accept:\n\n{settings.APP_BASE_URL}/api/v1/invitations/accept?token={token}\n\n"
        body += "This link expires in 7 days."
        send_email.delay([to_email], subject, body)
    except Exception as e:
        self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3, queue="high")
def send_password_reset_email(self, to_email: NameEmail, token: str):
    try:
        subject = "Password Reset Request"
        body = f"Click the link to reset your password:\n\n{settings.APP_BASE_URL}/api/v1/auth/reset-password?token={token}"
        send_email.delay([to_email], subject, body)
    except Exception as e:
        self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3, queue="high")
def send_card_assignment_email(
    self, to_email: NameEmail, card_title: str, assigned_by: str
):
    try:
        subject = f"You were assigned to card '{card_title}'"
        body = f"{assigned_by} assigned you to the card '{card_title}'. Check it out in the board."
        send_email.delay([to_email], subject, body)
    except Exception as e:
        self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3, queue="high")
def send_mention_notification(
    self, to_email: str, card_title: str, mentioned_by: str, comment_text: str
):
    try:
        subject = f"You were mentioned in a comment on '{card_title}'"
        body = f"""
        Hi,
        {mentioned_by} mentioned you in a comment on the card '{card_title}'.

        Comment:
        {comment_text}

        Please check the board for more details.
        """

        send_email.delay([to_email], subject, body)

    except Exception as e:
        self.retry(exc=e, countdown=60)
