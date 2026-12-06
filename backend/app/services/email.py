from __future__ import annotations

from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import aiosmtplib
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings
from app.core.i18n import translate
from app.models.user import User

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "email"

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)


def format_start(value: datetime, locale: str) -> str:
    local = value.astimezone()
    if locale == "ru":
        return local.strftime("%d.%m.%Y %H:%M")
    return local.strftime("%Y-%m-%d %H:%M")


def render_reminder(
    locale: str, task_title: str, start_at: datetime
) -> tuple[str, str, str]:
    locale = locale if locale in ("en", "ru") else "en"
    subject = translate(
        "email.reminder.subject", locale, task_title=task_title
    )
    context = {
        "subject": subject,
        "task_title": task_title,
        "start": format_start(start_at, locale),
        "locale": locale,
    }
    html = _env.get_template(f"{locale}/reminder.html").render(**context)
    text = _env.get_template(f"{locale}/reminder.txt").render(**context)
    return subject, html, text


async def send_reminder(
    user: User, task_title: str, start_at: datetime
) -> None:
    settings = get_settings()
    subject, html, text = render_reminder(user.locale, task_title, start_at)

    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = user.email
    message["Subject"] = subject
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    await aiosmtplib.send(
        message,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username,
        password=settings.smtp_password,
        use_tls=settings.smtp_use_tls,
        timeout=10,
    )
