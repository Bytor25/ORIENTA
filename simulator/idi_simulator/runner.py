"""Bucle del simulador: cada intervalo, cada estación publica un mensaje."""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Iterable

from .faults import Fault, apply_faults
from .payloads import SimStation, readings_topic
from .publishers import Publisher

LOGGER = logging.getLogger(__name__)

DEFAULT_INTERVAL_SECONDS = 30.0  # un mensaje cada 30 s (contextualización §1.4)


@dataclass(frozen=True)
class Published:
    station: str
    topic: str
    payload: str
    elapsed: float


class Simulator:
    def __init__(
        self,
        stations: Iterable[SimStation],
        publisher: Publisher,
        faults: Iterable[Fault] = (),
        interval: float = DEFAULT_INTERVAL_SECONDS,
        now_fn: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        sleep_fn: Callable[[float], None] = time.sleep,
        seed: int | None = None,
    ) -> None:
        self.stations = list(stations)
        self.publisher = publisher
        self.faults = list(faults)
        self.interval = interval
        self._now = now_fn
        self._sleep = sleep_fn
        self._rng = random.Random(seed)
        self._tick = 0

    def tick(self, elapsed: float) -> list[Published]:
        """Genera y publica el mensaje de este instante para cada estación."""
        now = self._now()
        sent: list[Published] = []
        for station in self.stations:
            active = [
                f
                for f in self.faults
                if f.matches(station.code) and f.is_active(elapsed)
            ]
            message = station.reading(now)
            for payload in apply_faults(message, active, self._tick, now, self._rng):
                topic = readings_topic(station.code)
                self.publisher.publish(station.code, topic, payload)
                sent.append(Published(station.code, topic, payload, elapsed))
        self._tick += 1
        return sent

    def run(self, ticks: int | None = None, duration: float | None = None) -> int:
        """Publica hasta completar ``ticks`` rondas o ``duration`` segundos.

        Sin ninguno de los dos, corre hasta que se interrumpa (Ctrl+C).
        Devuelve el número de mensajes publicados.
        """
        total = 0
        elapsed = 0.0
        count = 0
        try:
            while True:
                if ticks is not None and count >= ticks:
                    break
                if duration is not None and elapsed >= duration:
                    break
                total += len(self.tick(elapsed))
                count += 1
                self._sleep(self.interval)
                elapsed += self.interval
        except KeyboardInterrupt:
            LOGGER.info("Interrumpido por el usuario")
        finally:
            self.publisher.close()
        return total
