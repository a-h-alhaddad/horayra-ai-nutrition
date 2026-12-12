"""Email delivery. Add a provider by implementing Sender and extending get_sender()."""
import smtplib
import uuid
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from ..config import Settings, get_settings


class EmailError(Exception):
    """str(error) is a code the frontend can translate."""


class Sender(Protocol):
    mode: str

    def send(self, message: EmailMessage) -> str | None: ...


class OutboxSender:
    """Writes .eml files locally. Nothing leaves the computer."""

    mode = "outbox"

    def __init__(self, folder: Path):
        self.folder = folder

    def send(self, message: EmailMessage) -> str:
        self.folder.mkdir(parents=True, exist_ok=True)
        name = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}.eml"
        (self.folder / name).write_bytes(bytes(message))
        return name


class SmtpSender:
    mode = "smtp"

    def __init__(self, settings: Settings):
        self.s = settings

    def send(self, message: EmailMessage) -> None:
        try:
            with smtplib.SMTP(self.s.smtp_host, self.s.smtp_port, timeout=20) as server:
                if self.s.smtp_starttls:
                    server.starttls()
                if self.s.smtp_username:
                    server.login(self.s.smtp_username, self.s.smtp_password)
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            raise EmailError("smtp_failed") from error


def get_sender() -> Sender:
    s = get_settings()
    if s.email_mode == "smtp":
        if not s.smtp_host:
            raise EmailError("smtp_not_configured")
        return SmtpSender(s)
    return OutboxSender(s.storage_path / "outbox")
