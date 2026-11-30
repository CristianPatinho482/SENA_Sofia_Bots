#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Prueba de consola del módulo de automatización diaria.

Ejemplos:
    python test_scheduler.py
    python test_scheduler.py --programar 06:30
    python test_scheduler.py --cancelar
    python test_scheduler.py --simular --sin-reintentos
    python test_scheduler.py --solo-dashboard
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sofia_bots.config import cargar_config, normalizar_hora, resolver_ruta_destino
from sofia_bots.daily_job import estado_actual, run_daily
from sofia_bots.dashboard_pipeline import leer_estado
from sofia_bots.scheduler_manager import (
    cancelar_tarea,
    programar_tarea_diaria,
    resumen_legible,
    verificar_estado,
)


def mostrar_estado(config_path: Path | None) -> int:
    estado = verificar_estado(config_path=config_path)
    print(resumen_legible(estado))
    print(f"Log diario: {Path('logs') / 'ejecucion_diaria.log'}")
    ultima = leer_estado()
    if ultima:
        print("\nÚltima actualización del tablero:")
        print(json.dumps(ultima, ensure_ascii=False, indent=2))
    else:
        print("\nTodavía no hay una actualización del tablero registrada.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="config.json alternativo.")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument(
        "--programar",
        metavar="HH:MM",
        help="Crea o reemplaza la tarea diaria de Windows.",
    )
    grupo.add_argument(
        "--cancelar",
        action="store_true",
        help="Elimina la tarea diaria de Windows.",
    )
    grupo.add_argument(
        "--simular",
        action="store_true",
        help="Ejecuta la rutina completa una vez (puede abrir el navegador).",
    )
    grupo.add_argument(
        "--solo-dashboard",
        action="store_true",
        help="Reprocesa Inasistencias.xls sin descargar de Sofía Plus.",
    )
    parser.add_argument(
        "--sin-reintentos",
        action="store_true",
        help="Con --simular, no espera los reintentos de 5/15/30 minutos.",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.programar:
            hora = normalizar_hora(args.programar)
            resultado = programar_tarea_diaria(hora, config_path=args.config)
            print(
                f"Tarea '{resultado['nombre']}' programada a las {resultado['hora']} "
                f"con {resultado['metodo']}."
            )
            return mostrar_estado(args.config)

        if args.cancelar:
            resultado = cancelar_tarea(config_path=args.config)
            print(f"Tarea '{resultado['nombre']}' eliminada.")
            return mostrar_estado(args.config)

        if args.simular or args.solo_dashboard:
            return run_daily(
                config_path=args.config,
                reintentos=not args.sin_reintentos,
                solo_dashboard=args.solo_dashboard,
                verbose=args.verbose,
            )

        # Validación rápida sin tocar Windows.
        config = cargar_config(args.config)
        print("Configuración válida.")
        print(f"Hora: {config['hora_ejecucion']}")
        print(f"Modo diario: {config['modo_diario_activo']}")
        print(f"Destino: {resolver_ruta_destino(config)}")
        print(f"Reintentos: {config['reintentos_minutos']} minutos")
        print(f"Headless: {config['headless']}")
        print()
        return mostrar_estado(args.config)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
