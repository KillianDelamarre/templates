"""Sends email. Call it with BackgroundTasks, so a slow mail server doesn't hold up a request."""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import get_settings

log = logging.getLogger("uvicorn.error")


def send_email(to: str, subject: str, text: str) -> None:
    settings = get_settings()
    if settings.email_delivery == "log":
        log.info("Email to %s: %s\n%s", to, subject, text)
        return
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.email_from, to, subject
    message.set_content(text)
    context = ssl.create_default_context()
    # Port 465 is encrypted from the start. Others switch to encryption after connecting.
    if settings.smtp_port == 465:
        server = smtplib.SMTP_SSL(settings.smtp_host, 465, timeout=20, context=context)
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
    with server:
        if settings.smtp_port != 465:
            server.starttls(context=context)
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)


def send_verification(to: str, token: str) -> None:
    link = f"{get_settings().app_url}/verify-email?token={token}"
    send_email(
        to,
        "Confirm your email",
        f"Confirm your email address:\n{link}\n\n"
        "If you didn't sign up, ignore this email and don't open the link.",
    )


def send_password_reset(to: str, token: str) -> None:
    link = f"{get_settings().app_url}/reset-password?token={token}"
    send_email(
        to,
        "Reset your password",
        f"Choose a new password within the next hour:\n{link}\n\n"
        "If you didn't ask for this, you can ignore this email.",
    )
