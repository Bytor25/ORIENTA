"""Dirección <-> coordenadas (HU-2.3.2, RF-52). Servicio externo: ``PA-45`` sigue abierto.

La implementación por defecto usa Nominatim (OpenStreetMap), gratuito con límites
de uso: **máximo 1 solicitud por segundo**, un ``User-Agent`` que identifique la
aplicación, atribución a OpenStreetMap y sin consultas masivas
(``https://operations.osmfoundation.org/policies/nominatim/``). Es el uso
administrativo previsto: unas pocas consultas al crear o editar estaciones.

El ``User-Agent`` es genérico y no lleva datos de personas ni del proyecto.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.exceptions import ExternalServiceError

LOGGER = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://nominatim.openstreetmap.org"
DEFAULT_USER_AGENT = "idi-fr-05-platform/0.1"


@dataclass(frozen=True)
class Place:
    latitude: float
    longitude: float
    address: str


class Geocoder(Protocol):
    def search(self, query: str) -> list[Place]: ...

    def reverse(self, latitude: float, longitude: float) -> Place | None: ...


class NominatimGeocoder:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        user_agent: str = DEFAULT_USER_AGENT,
        client: httpx.Client | None = None,
        min_interval: float = 1.0,
        timeout: float = 8.0,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        self._headers = {"User-Agent": user_agent, "Accept-Language": "es"}
        self._min_interval = min_interval
        self._monotonic = monotonic
        self._sleep = sleep
        self._lock = threading.Lock()
        self._last_call: float | None = None

    def _throttle(self) -> None:
        """Respeta el límite de 1 solicitud por segundo de Nominatim."""
        with self._lock:
            now = self._monotonic()
            if self._last_call is not None:
                wait = self._min_interval - (now - self._last_call)
                if wait > 0:
                    self._sleep(wait)
                    now = self._monotonic()
            self._last_call = now

    def _get(self, path: str, params: dict) -> object:
        self._throttle()
        try:
            response = self._client.get(f"{self._base}{path}", params=params, headers=self._headers)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            LOGGER.warning("Falló el servicio de geocodificación: %s", exc)
            raise ExternalServiceError("El servicio de direcciones no está disponible") from exc

    def search(self, query: str) -> list[Place]:
        query = query.strip()
        if not query:
            return []
        data = self._get(
            "/search",
            {"q": query, "format": "jsonv2", "limit": 5, "countrycodes": "co", "addressdetails": 0},
        )
        places: list[Place] = []
        for item in data if isinstance(data, list) else []:
            try:
                places.append(
                    Place(float(item["lat"]), float(item["lon"]), str(item["display_name"]))
                )
            except (KeyError, TypeError, ValueError):
                continue
        return places

    def reverse(self, latitude: float, longitude: float) -> Place | None:
        data = self._get(
            "/reverse",
            {"lat": latitude, "lon": longitude, "format": "jsonv2", "zoom": 18},
        )
        if not isinstance(data, dict) or "display_name" not in data:
            return None  # sin resultado (por ejemplo, en el mar)
        return Place(latitude, longitude, str(data["display_name"]))
