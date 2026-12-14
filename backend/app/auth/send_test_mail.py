"""Comprueba la configuración de correo enviando un mensaje de prueba.

    python -m app.auth.send_test_mail destinatario@ejemplo.org

Usa las variables ``EMAIL_BACKEND`` y ``SMTP_*`` (del entorno o de ``backend/.env``).
"""

from __future__ import annotations

import sys

from app.auth.mail import SmtpEmailSender
from app.config.settings import get_settings


def main(argv: list[str]) -> int:
    if len(argv) != 1 or "@" not in argv[0]:
        print("Uso: python -m app.auth.send_test_mail destinatario@ejemplo.org")
        return 2
    settings = get_settings()
    if settings.email_backend != "smtp" or not settings.smtp_host or not settings.smtp_from:
        print("Falta configurar el correo: EMAIL_BACKEND=smtp, SMTP_HOST y SMTP_FROM.")
        return 1
    sender = SmtpEmailSender(
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_username,
        settings.smtp_password.get_secret_value(),
        settings.smtp_from,
    )
    try:
        sender.send(argv[0], "Prueba de correo de ORIENTA", "Si lee esto, el envío funciona.")
    except Exception as exc:  # se muestra la causa: es una herramienta de diagnóstico
        print(f"No se pudo enviar ({type(exc).__name__}): {exc}")
        return 1
    print(f"Enviado a {argv[0]}. Revise la bandeja de entrada y la de spam.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
