"""
Email notification service (async-wrapped SMTP).
"""
from __future__ import annotations

import asyncio
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import partial
from typing import List

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


def _send_sync(to: List[str], subject: str, html: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.APP_NAME} <{settings.EMAIL_FROM}>"
    msg["To"] = ", ".join(to)
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=30) as s:
        if settings.SMTP_TLS:
            s.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        s.sendmail(settings.EMAIL_FROM, to, msg.as_string())
    logger.info("email_sent", to=to, subject=subject)


async def send_email(to: List[str], subject: str, html: str) -> None:
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, partial(_send_sync, to, subject, html))


def _wrap(title: str, body: str) -> str:
    return f"""
    <html><body style="font-family:Arial,sans-serif;background:#f4f4f4;padding:20px">
    <div style="max-width:600px;margin:auto;background:#fff;border-radius:8px;padding:30px">
    <h2 style="color:#2d3748">{title}</h2>{body}
    <hr><p style="color:#a0aec0;font-size:12px">{settings.APP_NAME}</p>
    </div></body></html>"""


async def send_attendance_confirmation(email: str, name: str, time: str) -> None:
    await send_email([email], "Attendance Marked", _wrap(
        "Attendance Confirmed ✅",
        f"<p>Hello <b>{name}</b>, your attendance was recorded at <b>{time}</b>.</p>",
    ))


async def send_password_reset(email: str, name: str, token: str) -> None:
    url = f"http://localhost:8000/api/v1/auth/reset-password?token={token}"
    await send_email([email], "Password Reset", _wrap(
        "Password Reset",
        f'<p>Hi <b>{name}</b>, click below to reset your password:</p>'
        f'<a href="{url}" style="display:inline-block;padding:12px 24px;'
        f'background:#e53e3e;color:#fff;border-radius:6px;text-decoration:none;margin-top:12px">'
        f'Reset Password</a><p style="color:#a0aec0;margin-top:12px">Expires in 1 hour.</p>',
    ))


async def send_unknown_face_alert(admin_email: str, camera: str, time: str) -> None:
    await send_email([admin_email], "Unknown Face Detected", _wrap(
        "🚨 Unknown Face Alert",
        f"<p>An unknown face was detected at <b>{camera}</b> at <b>{time}</b>.</p>",
    ))
