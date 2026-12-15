"""Envío de correo (``ADR-0017``: Gmail en desarrollo; el de producción depende del dominio, ``D-12``).

Dos implementaciones detrás de un mismo puerto:

- ``LogEmailSender`` (desarrollo): escribe el mensaje en el registro, con el enlace, y no envía nada.
  **No usar en producción**: el enlace de recuperación quedaría en los registros.
- ``SmtpEmailSender``: SMTP con STARTTLS (o SSL en el puerto 465); funciona con cualquier proveedor.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol

log = logging.getLogger("auth.mail")


class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class LogEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []  # útil en pruebas

    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append((to, subject, body))
        log.warning("CORREO (modo desarrollo, no se envía) a=%s asunto=%s\n%s", to, subject, body)


class SmtpEmailSender:
    def __init__(
        self, host: str, port: int, username: str, password: str, sender: str, timeout: float = 15.0
    ) -> None:
        self._host, self._port, self._username, self._password = host, port, username, password
        self._sender, self._timeout = sender, timeout

    def send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = self._sender, to, subject
        message.set_content(body)
        context = ssl.create_default_context()
        if self._port == 465:
            with smtplib.SMTP_SSL(
                self._host, self._port, timeout=self._timeout, context=context
            ) as smtp:
                self._deliver(smtp, message)
        else:
            with smtplib.SMTP(self._host, self._port, timeout=self._timeout) as smtp:
                smtp.starttls(context=context)
                self._deliver(smtp, message)

    def _deliver(self, smtp: smtplib.SMTP, message: EmailMessage) -> None:
        if self._username:
            smtp.login(self._username, self._password)
        smtp.send_message(message)
