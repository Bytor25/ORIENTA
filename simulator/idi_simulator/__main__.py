"""Línea de comandos del simulador: ``python -m idi_simulator``."""

from __future__ import annotations

import argparse
import logging
import sys

from .catalog import DEFAULT_SENSORS, SENSORS, VARIABLES
from .faults import MODES, parse_fault
from .payloads import SimStation, default_station_codes
from .publishers import PahoPublisher, PrintPublisher, load_credentials
from .runner import DEFAULT_INTERVAL_SECONDS, Simulator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m idi_simulator",
        description=(
            "Simulador de estaciones IDI-FR-05: publica por MQTT, con el mismo "
            "contrato que las estaciones reales, un mensaje por estación cada "
            "intervalo."
        ),
    )
    parser.add_argument("--host", default="localhost", help="bróker MQTT (def.: localhost)")
    parser.add_argument(
        "--port", type=int, default=1883, help="puerto (def.: 1883; con TLS use 8883)"
    )
    parser.add_argument("--tls", action="store_true", help="conectar con TLS")
    parser.add_argument("--cafile", help="certificado de la autoridad (CA) para TLS")
    parser.add_argument(
        "--credentials",
        help='JSON {"est-001": {"username": "...", "password": "..."}}; no pase contraseñas por la línea de comandos',
    )
    parser.add_argument("--stations", type=int, default=5, help="número de estaciones (def.: 5)")
    parser.add_argument(
        "--station-codes", nargs="+", help="códigos de estación (reemplaza --stations)"
    )
    parser.add_argument(
        "--sensors",
        nargs="+",
        default=list(DEFAULT_SENSORS),
        choices=sorted(SENSORS),
        help="sensores de cada estación (def.: los tres iniciales)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL_SECONDS,
        help="segundos entre mensajes (def.: 30)",
    )
    parser.add_argument("--ticks", type=int, help="número de rondas a publicar (def.: sin fin)")
    parser.add_argument("--duration", type=float, help="segundos a simular (def.: sin fin)")
    parser.add_argument("--seed", type=int, help="semilla para resultados reproducibles")
    parser.add_argument(
        "--fault",
        action="append",
        default=[],
        metavar="ESTACION:MODO[:opcion=valor...]",
        help=f"escenario de fallo; modos: {', '.join(MODES)}. Repetible",
    )
    parser.add_argument(
        "--override",
        action="append",
        default=[],
        metavar="VARIABLE=VALOR[@ESTACION]",
        help="fija el valor de una variable (por ejemplo pm25=80) para superar un umbral. Repetible",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="imprimir los mensajes en lugar de publicarlos"
    )
    parser.add_argument("--qos", type=int, choices=(0, 1), default=1)
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser


def _apply_overrides(stations: list[SimStation], specs: list[str]) -> None:
    for spec in specs:
        target = None
        body = spec
        if "@" in spec:
            body, target = spec.rsplit("@", 1)
        if "=" not in body:
            raise ValueError(f"--override '{spec}' inválido: use VARIABLE=VALOR[@ESTACION]")
        variable, value = body.split("=", 1)
        if variable not in VARIABLES:
            raise ValueError(f"Variable desconocida '{variable}'; opciones: {sorted(VARIABLES)}")
        selected = [s for s in stations if target in (None, s.code)]
        if not selected:
            raise ValueError(f"Estación desconocida en --override '{spec}'")
        for station in selected:
            station.set_override(variable, float(value))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        codes = args.station_codes or default_station_codes(args.stations)
        stations = [SimStation(code, tuple(args.sensors), seed=args.seed) for code in codes]
        _apply_overrides(stations, args.override)
        faults = [parse_fault(spec) for spec in args.fault]
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        publisher = PrintPublisher()
    else:
        credentials = load_credentials(args.credentials) if args.credentials else None
        publisher = PahoPublisher(
            args.host,
            args.port,
            codes,
            credentials=credentials,
            use_tls=args.tls,
            cafile=args.cafile,
            qos=args.qos,
        )

    simulator = Simulator(stations, publisher, faults, interval=args.interval, seed=args.seed)
    sent = simulator.run(ticks=args.ticks, duration=args.duration)
    logging.getLogger(__name__).info("Mensajes publicados: %d", sent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
