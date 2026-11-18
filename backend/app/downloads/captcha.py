"""Verificación *captcha* de la descarga (``PA-46``). El proveedor definitivo sigue abierto.

- ``NoCaptcha``: desactivado; acepta todo. Solo para desarrollo.
- ``TurnstileCaptcha``: Cloudflare Turnstile (gratuito). Implementado según su documentación pública
  y **no probado contra el servicio real**.
"""

from __future__ import annotations

import logging
from typing import Protocol

import httpx

log = logging.getLogger("downloads.captcha")

TURNSTILE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


class Captcha(Protocol):
    enabled: bool

    def verify(self, token: str | None, ip: str | None) -> bool: ...


class NoCaptcha:
    enabled = False

    def verify(self, token: str | None, ip: str | None) -> bool:
        return True


class TurnstileCaptcha:
    enabled = True

    def __init__(self, secret: str, timeout: float = 5.0, url: str = TURNSTILE_URL) -> None:
        self._secret, self._timeout, self._url = secret, timeout, url

    def verify(self, token: str | None, ip: str | None) -> bool:
        if not token:
            return False
        data = {"secret": self._secret, "response": token}
        if ip:
            data["remoteip"] = ip
        try:
            response = httpx.post(self._url, data=data, timeout=self._timeout)
            return bool(response.json().get("success"))
        except Exception:  # noqa: BLE001 - si el proveedor no responde, se rechaza (no se deja pasar)
            log.exception("No se pudo verificar el captcha")
            return False
