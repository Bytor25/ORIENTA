"""Huecos "sin datos" (RN-34, HU-2.2.5).

Se miden con la **hora de llegada al servidor**, no con la marca de tiempo de la
estación, porque esa marca puede estar mal. Un hueco es un periodo de más de
60 s sin mensajes (se perdieron 2 envíos seguidos con un envío cada 30 s). Se
muestran como "sin datos", sin interpolar.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

DEFAULT_GAP_THRESHOLD = timedelta(seconds=60)


@dataclass(frozen=True)
class Gap:
    start: datetime  # llegada del último mensaje antes del hueco
    end: datetime  # llegada del primer mensaje después del hueco

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


def find_gaps(
    arrivals: Iterable[datetime],
    threshold: timedelta = DEFAULT_GAP_THRESHOLD,
) -> list[Gap]:
    """Huecos entre llegadas consecutivas que superan ``threshold``."""
    gaps: list[Gap] = []
    previous: datetime | None = None
    for current in sorted(arrivals):
        if previous is not None and current - previous > threshold:
            gaps.append(Gap(previous, current))
        previous = current
    return gaps
