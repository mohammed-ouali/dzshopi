import asyncio

import resend

from app.core.config import settings


class EmailService:
    def __init__(self) -> None:
        resend.api_key = settings.resend_api_key

    async def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
    ) -> None:
        params: resend.Emails.SendParams = {
            "from": "DzShopi <onboarding@resend.dev>",
            "to": [to_email],
            "subject": "Reset your DzShopi password",
            "html": f"""
                <h2>Password Reset</h2>
                <p>We received a request to reset your password.</p>
                <p>
                    <a href="{reset_url}">Reset Password</a>
                </p>
                <p>If you did not request this, ignore this email.</p>
            """,
        }

        await asyncio.to_thread(
            resend.Emails.send,
            params,
        )


def get_email_service() -> EmailService:
    return EmailService()
