"""Servicio de alertas (HU-2.6.4 y HU-2.6.5).

* La marca de **vista es individual** por administrador (``RN-09``): marcar una alerta no la
  cambia para los demás, y se puede quitar.
* Abrir el detalle la marca como vista (``RF-161``).
* El contador de la barra lateral cuenta las alertas que **ese** administrador no ha visto
  (``RF-157``, ``RF-G05``).
* El detalle de una alerta *Warning* o *Critical* incluye la **foto fija** de los últimos 10
  registros tomada al generarla (``RQ-76``); una *Informative* no lleva tabla, solo la
  explicación y, si la hay, información adicional (``RF-164``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from app.alerts.repository import AlertFilters, AlertRecord, SqlAlertRepository
from app.auth.service import AdminPrincipal
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError

STATES = ("Warning", "Critical", "Informative")
MAX_PAGE = 200


@dataclass(frozen=True)
class AlertPage:
    items: list[AlertRecord]
    total: int
    limit: int
    offset: int


@dataclass(frozen=True)
class AlertDetail:
    alert: AlertRecord
    evidence_table: list[dict[str, Any]] | None  # solo Warning y Critical (RF-162, RF-163)
    extra: dict[str, Any] | None  # información adicional de las Informative (RF-164)


class AlertService:
    def __init__(
        self,
        repository: SqlAlertRepository,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repo = repository
        self._now = now_fn

    def list_alerts(
        self, admin: AdminPrincipal, filters: AlertFilters, limit: int = 50, offset: int = 0
    ) -> AlertPage:
        bad = [s for s in filters.states if s not in STATES]
        if bad:
            raise InvalidValidationError(
                "Estado de alerta no válido", {"fields": {"state": f"use {', '.join(STATES)}"}}
            )
        if filters.date_from and filters.date_to and filters.date_from > filters.date_to:
            raise InvalidValidationError(
                "El rango de fechas no es válido", {"fields": {"from": "debe ser anterior a 'to'"}}
            )
        limit = max(1, min(limit, MAX_PAGE))
        items, total = self._repo.list_alerts(admin.id, filters, limit, max(0, offset))
        return AlertPage(items, total, limit, max(0, offset))

    def unseen_count(self, admin: AdminPrincipal) -> int:
        return self._repo.unseen_count(admin.id)

    def set_seen(self, admin: AdminPrincipal, alert_id: int, seen: bool) -> bool:
        if self._repo.get(alert_id, admin.id) is None:
            raise ResourceNotFoundError("Alerta no encontrada")
        if seen:
            self._repo.mark_seen(alert_id, admin.id, self._now())
        else:
            self._repo.mark_unseen(alert_id, admin.id)
        return seen

    def detail(self, admin: AdminPrincipal, alert_id: int) -> AlertDetail:
        record = self._repo.get(alert_id, admin.id)
        if record is None:
            raise ResourceNotFoundError("Alerta no encontrada")
        self._repo.mark_seen(alert_id, admin.id, self._now())  # RF-161
        record = self._repo.get(alert_id, admin.id)
        assert record is not None  # noqa: S101
        evidence = record.evidence or {}
        if record.state in ("Warning", "Critical"):
            table = list(evidence.get("readings", []))
            extra = {k: v for k, v in evidence.items() if k != "readings"} or None
            return AlertDetail(record, table, extra)
        return AlertDetail(record, None, evidence or None)
